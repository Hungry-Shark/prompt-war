"""
User Liaison Agent — Extracts structured booking intent from natural language.

Uses Gemini 1.5 Flash to parse WhatsApp messages into JSON intents.
"""

import json
import logging

import google.generativeai as genai
from django.conf import settings

from .prompts import USER_LIAISON_SYSTEM_PROMPT, CONVERSATIONAL_FALLBACK_PROMPT

logger = logging.getLogger('agents.user_liaison')


class UserLiaisonAgent:
    """
    Extracts booking intent from user messages using Gemini 1.5 Flash.
    
    Returns structured JSON with: service, time_preference, location,
    max_budget, flexibility_score
    """

    def __init__(self):
        genai.configure(api_key=settings.GEMINI_API_KEY)
        self.model = genai.GenerativeModel(
            model_name=settings.GEMINI_MODEL,
            system_instruction=USER_LIAISON_SYSTEM_PROMPT,
        )
        self.fallback_model = genai.GenerativeModel(
            model_name=settings.GEMINI_MODEL,
            system_instruction=CONVERSATIONAL_FALLBACK_PROMPT,
        )

    def extract_intent(self, message: str) -> dict:
        """
        Extract booking intent from a user's WhatsApp message.
        
        Args:
            message: The raw text message from the user.
            
        Returns:
            dict with keys: service, time_preference, location, max_budget,
            flexibility_score. Returns None values for fields that can't be extracted.
        """
        try:
            response = self.model.generate_content(message)
            raw_text = response.text.strip()

            # Clean up potential markdown code blocks
            if raw_text.startswith('```'):
                raw_text = raw_text.split('\n', 1)[1]  # Remove first line
                raw_text = raw_text.rsplit('```', 1)[0]  # Remove last ```
                raw_text = raw_text.strip()

            intent = json.loads(raw_text)

            # Validate required structure
            required_keys = ['service', 'time_preference', 'location',
                           'max_budget', 'flexibility_score']
            for key in required_keys:
                if key not in intent:
                    intent[key] = None

            # Ensure flexibility_score is a float between 0 and 1
            if intent['flexibility_score'] is not None:
                intent['flexibility_score'] = max(0.0, min(1.0,
                    float(intent['flexibility_score'])))

            logger.info(f'Extracted intent: {json.dumps(intent)}')
            return intent

        except json.JSONDecodeError as e:
            logger.warning(f'Failed to parse Gemini response as JSON: {e}')
            return self._empty_intent()
        except Exception as e:
            logger.error(f'Error in User Liaison agent: {e}')
            return self._empty_intent()

    def is_booking_intent(self, intent: dict) -> bool:
        """Check if the extracted intent has enough info to proceed with booking."""
        return intent.get('service') is not None

    def get_fallback_response(self, message: str) -> str:
        """
        Generate a conversational response when intent extraction fails.
        
        Used when the user's message doesn't contain a clear booking request.
        """
        try:
            response = self.fallback_model.generate_content(message)
            return response.text.strip()
        except Exception as e:
            logger.error(f'Error generating fallback response: {e}')
            return ("👋 Hey! I'm SlotWise — I help you book appointments at salons, "
                    "clinics, restaurants & more. What would you like to book today?")

    @staticmethod
    def _empty_intent() -> dict:
        """Return an empty intent structure."""
        return {
            'service': None,
            'time_preference': None,
            'location': None,
            'max_budget': None,
            'flexibility_score': None,
        }
