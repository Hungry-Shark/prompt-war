"""
Orchestrator — Coordinates the full booking flow across all agents.

Flow:
    1. User Liaison → Extract intent
    2. Searcher → Find providers (Google Maps + Firestore)
    3. Negotiator → Evaluate offers
    4. Clerk → Generate confirmation + calendar link
"""

import json
import logging

from .user_liaison import UserLiaisonAgent
from .negotiator import NegotiatorAgent
from .clerk import ClerkAgent

logger = logging.getLogger('agents.orchestrator')


class BookingOrchestrator:
    """
    Main orchestrator that coordinates all agents for a booking request.
    
    Usage:
        orchestrator = BookingOrchestrator()
        result = orchestrator.process_booking(phone, message)
    """

    def __init__(self):
        self.liaison = UserLiaisonAgent()
        self.negotiator = NegotiatorAgent()
        self.clerk = ClerkAgent()

    def process_booking(self, phone: str, message: str) -> dict:
        """
        Process a complete booking flow from user message to confirmation.
        
        Args:
            phone: User's phone number
            message: Raw WhatsApp message text
            
        Returns:
            dict with: status, reply_message, booking_id (if confirmed)
        """
        logger.info(f'🎯 Starting booking flow for {phone}')

        # =====================================================================
        # STEP 1: Extract Intent (User Liaison Agent)
        # =====================================================================
        logger.info('Step 1: Extracting intent...')
        intent = self.liaison.extract_intent(message)

        if not self.liaison.is_booking_intent(intent):
            # Not a booking request — send conversational response
            fallback_reply = self.liaison.get_fallback_response(message)
            self._save_conversation(phone, message, fallback_reply, intent)
            return {
                'status': 'conversational',
                'reply_message': fallback_reply,
                'booking_id': None,
            }

        logger.info(f'Intent extracted: {json.dumps(intent)}')

        # Save conversation with intent
        self._save_conversation(phone, message, None, intent)

        # =====================================================================
        # STEP 2: Search for Providers
        # =====================================================================
        logger.info('Step 2: Searching providers...')
        providers = self._search_providers(intent)

        if not providers:
            no_provider_msg = (
                f"😔 Sorry, I couldn't find any {intent['service']} "
                f"providers near {intent.get('location', 'your area')} right now. "
                f"Try a different location or service?\n\nPowered by SlotWise ✨"
            )
            return {
                'status': 'no_providers',
                'reply_message': no_provider_msg,
                'booking_id': None,
            }

        # =====================================================================
        # STEP 3: Negotiate with Best Provider
        # =====================================================================
        logger.info(f'Step 3: Negotiating with {len(providers)} providers...')
        booking_result = None

        for provider in providers[:3]:  # Try top 3 providers
            offer = {
                'provider_name': provider.get('name'),
                'price': provider.get('base_price', 0),
                'available_time': provider.get('next_available', intent.get('time_preference')),
                'service_offered': intent['service'],
            }

            user_limits = {
                'service': intent['service'],
                'time_preference': intent.get('time_preference'),
                'max_budget': intent.get('max_budget'),
                'flexibility_score': intent.get('flexibility_score', 0.5),
            }

            negotiation = self.negotiator.negotiate(user_limits, offer)
            logger.info(f'Negotiation with {provider["name"]}: {negotiation["decision"]}')

            if negotiation['decision'] == 'ACCEPT':
                booking_result = {
                    'provider': provider,
                    'offer': offer,
                    'negotiation': negotiation,
                }
                break
            elif negotiation['decision'] == 'COUNTER':
                # For now, auto-accept counter (provider accepts our counter)
                booking_result = {
                    'provider': provider,
                    'offer': {**offer, **(negotiation.get('counter_offer') or {})},
                    'negotiation': negotiation,
                }
                break

        if not booking_result:
            reject_msg = (
                f"😕 I found some {intent['service']} providers, but none matched "
                f"your budget of ₹{intent.get('max_budget', 'any')}. "
                f"Would you like to adjust your budget or try a different time?\n\n"
                f"Powered by SlotWise ✨"
            )
            return {
                'status': 'negotiation_failed',
                'reply_message': reject_msg,
                'booking_id': None,
            }

        # =====================================================================
        # STEP 4: Confirm Booking (Clerk Agent)
        # =====================================================================
        logger.info('Step 4: Generating confirmation...')
        provider = booking_result['provider']
        final_offer = booking_result['offer']

        # Save booking to Firestore
        booking_data = {
            'user_phone': phone,
            'provider_id': provider.get('id', ''),
            'provider_name': provider.get('name'),
            'service': intent['service'],
            'requested_time': intent.get('time_preference'),
            'confirmed_time': final_offer.get('available_time', intent.get('time_preference')),
            'price_offered': final_offer.get('price', 0),
            'price_confirmed': final_offer.get('price', 0),
            'status': 'confirmed',
            'location': provider.get('address', intent.get('location', '')),
        }

        from core.firestore_client import db
        booking_id = db.create_booking(booking_data)

        # Generate confirmation message
        confirmation = self.clerk.generate_confirmation({
            'provider_name': provider.get('name'),
            'service': intent['service'],
            'confirmed_time': final_offer.get('available_time', intent.get('time_preference')),
            'price': final_offer.get('price', 0),
            'location': provider.get('address', ''),
            'duration_minutes': 60,
        })

        logger.info(f'✅ Booking confirmed: {booking_id}')

        return {
            'status': 'confirmed',
            'reply_message': confirmation,
            'booking_id': booking_id,
        }

    def _search_providers(self, intent: dict) -> list:
        """
        Search for matching providers using Google Maps + Firestore.
        
        Falls back to Firestore-only if Maps API is unavailable.
        """
        try:
            from core.maps_search import search_nearby_providers
            providers = search_nearby_providers(
                service_type=intent.get('service', ''),
                location=intent.get('location', ''),
            )
            if providers:
                return providers
        except ImportError:
            logger.debug('Maps search not available, using Firestore only')
        except Exception as e:
            logger.warning(f'Maps search failed: {e}')

        # Fallback: search Firestore
        from core.firestore_client import db
        return db.search_providers(category=intent.get('service'))

    def _save_conversation(self, phone: str, user_msg: str,
                           bot_reply: str = None, intent: dict = None) -> None:
        """Save conversation to Firestore."""
        try:
            from core.firestore_client import db
            db.update_conversation(phone, user_msg, role='user', intent=intent)
            if bot_reply:
                db.update_conversation(phone, bot_reply, role='assistant')
        except Exception as e:
            logger.error(f'Error saving conversation: {e}')
