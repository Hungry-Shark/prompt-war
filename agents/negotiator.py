"""
Negotiation Agent — Handles provider offer evaluation and counter-offers.

Uses Gemini 1.5 Flash to make intelligent accept/reject/counter decisions
based on user constraints and provider offers.
"""

import json
import logging

import google.generativeai as genai
from django.conf import settings

from .prompts import NEGOTIATOR_SYSTEM_PROMPT

logger = logging.getLogger('agents.negotiator')


class NegotiatorAgent:
    """
    Evaluates provider offers against user constraints.
    
    Decisions: ACCEPT, REJECT, or COUNTER
    Never exceeds user's max_budget in counter-offers.
    """

    def __init__(self):
        genai.configure(api_key=settings.GEMINI_API_KEY)
        self.model = genai.GenerativeModel(
            model_name=settings.GEMINI_MODEL,
            system_instruction=NEGOTIATOR_SYSTEM_PROMPT,
        )

    def negotiate(self, user_limits: dict, provider_offer: dict) -> dict:
        """
        Evaluate a provider's offer against user's limits.
        
        Args:
            user_limits: {service, time_preference, max_budget, flexibility_score}
            provider_offer: {provider_name, price, available_time, service_offered}
            
        Returns:
            dict with: decision (ACCEPT/REJECT/COUNTER), counter_offer, reason
        """
        try:
            prompt = (
                f"User limits: {json.dumps(user_limits)}\n"
                f"Provider offer: {json.dumps(provider_offer)}"
            )

            response = self.model.generate_content(prompt)
            raw_text = response.text.strip()

            # Clean up potential markdown code blocks
            if raw_text.startswith('```'):
                raw_text = raw_text.split('\n', 1)[1]
                raw_text = raw_text.rsplit('```', 1)[0]
                raw_text = raw_text.strip()

            result = json.loads(raw_text)

            # Validate decision
            valid_decisions = ['ACCEPT', 'REJECT', 'COUNTER']
            if result.get('decision') not in valid_decisions:
                result['decision'] = 'REJECT'
                result['reason'] = 'Invalid decision from negotiation agent'

            # Safety check: counter offer must not exceed budget
            if (result['decision'] == 'COUNTER' and
                    result.get('counter_offer') and
                    user_limits.get('max_budget')):
                counter_price = result['counter_offer'].get('price', 0)
                if counter_price > user_limits['max_budget']:
                    result['counter_offer']['price'] = user_limits['max_budget']

            logger.info(f'Negotiation result: {result["decision"]} — {result.get("reason")}')
            return result

        except json.JSONDecodeError as e:
            logger.warning(f'Failed to parse negotiation response: {e}')
            return self._auto_negotiate(user_limits, provider_offer)
        except Exception as e:
            logger.error(f'Error in Negotiator agent: {e}')
            return self._auto_negotiate(user_limits, provider_offer)

    def _auto_negotiate(self, user_limits: dict, provider_offer: dict) -> dict:
        """
        Fallback rule-based negotiation when Gemini fails.
        
        Simple logic:
        - Within budget → ACCEPT
        - Within 20% over → COUNTER at max_budget
        - Over 20% → REJECT
        """
        max_budget = user_limits.get('max_budget')
        offer_price = provider_offer.get('price', 0)

        if max_budget is None:
            return {
                'decision': 'ACCEPT',
                'counter_offer': None,
                'reason': 'No budget limit set, accepting offer.',
            }

        if offer_price <= max_budget:
            return {
                'decision': 'ACCEPT',
                'counter_offer': None,
                'reason': f'Price ₹{offer_price} is within budget of ₹{max_budget}.',
            }

        if offer_price <= max_budget * 1.2:
            return {
                'decision': 'COUNTER',
                'counter_offer': {'price': max_budget},
                'reason': f'Price ₹{offer_price} is slightly over budget. Countering at ₹{max_budget}.',
            }

        return {
            'decision': 'REJECT',
            'counter_offer': None,
            'reason': f'Price ₹{offer_price} exceeds budget of ₹{max_budget} by too much.',
        }
