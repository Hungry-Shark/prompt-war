"""
Celery Tasks — Async background processing for SlotWise booking pipeline.

Tasks:
    - process_booking_intent: Main task fired by WhatsApp webhook
    - send_whatsapp_reply: Sends response back to user via WhatsApp Business API
"""

import logging
from celery import shared_task

logger = logging.getLogger('slotwise.tasks')


@shared_task(bind=True, max_retries=3, default_retry_delay=10)
def process_booking_intent(self, payload: dict):
    """
    Main Celery task — processes a WhatsApp message through the full agent pipeline.
    
    Fired by the webhook view as fire-and-forget so Meta gets a 200 response
    within the required 5-second window.
    
    Flow:
        1. Get or create user in Firestore
        2. Run BookingOrchestrator (Liaison → Search → Negotiate → Clerk)
        3. Send WhatsApp reply with result
    
    Args:
        payload: Parsed WhatsApp message with keys: phone, name, message,
                 message_type, message_id, timestamp
    """
    phone = payload.get('phone', '')
    message = payload.get('message', '')
    name = payload.get('name', '')

    logger.info(f'🚀 Processing booking intent for {phone}: "{message[:50]}..."')

    try:
        # Step 1: Ensure user exists in Firestore
        from core.firestore_client import db
        user = db.get_or_create_user(phone)

        # Update name if we got it from WhatsApp
        if name and not user.get('name'):
            db.update_user(phone, {'name': name})

        # Step 2: Run the full agent pipeline
        from agents.orchestrator import BookingOrchestrator
        orchestrator = BookingOrchestrator()
        result = orchestrator.process_booking(phone, message)

        # Step 3: Send reply back via WhatsApp
        reply_message = result.get('reply_message', '')
        if reply_message:
            send_whatsapp_reply.delay(phone, reply_message)

        logger.info(
            f'✅ Booking flow completed for {phone}: '
            f'status={result["status"]}, booking_id={result.get("booking_id")}'
        )

        return {
            'status': result['status'],
            'phone': phone,
            'booking_id': result.get('booking_id'),
        }

    except Exception as e:
        logger.error(f'❌ Error processing booking for {phone}: {e}')

        # Send error message to user
        error_msg = (
            "😔 Sorry, something went wrong while processing your request. "
            "Please try again in a moment!\n\nPowered by SlotWise ✨"
        )
        try:
            send_whatsapp_reply.delay(phone, error_msg)
        except Exception:
            pass

        # Retry the task if we haven't hit max retries
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=5)
def send_whatsapp_reply(self, phone: str, message: str):
    """
    Send a WhatsApp message back to the user via Meta's Business API.
    
    Args:
        phone: Recipient phone number (E.164 format without +)
        message: Text message to send
    """
    try:
        from core.whatsapp_sender import send_whatsapp_message
        success = send_whatsapp_message(phone, message)

        if success:
            logger.info(f'📤 WhatsApp reply sent to {phone}')
        else:
            logger.warning(f'⚠️ WhatsApp reply may not have been delivered to {phone}')

        return {'sent': success, 'phone': phone}

    except Exception as e:
        logger.error(f'❌ Failed to send WhatsApp reply to {phone}: {e}')
        raise self.retry(exc=e)


@shared_task
def seed_mock_providers():
    """
    Seed Firestore with mock service providers for demo purposes.
    
    Run with: python manage.py shell -c "from core.tasks import seed_mock_providers; seed_mock_providers.delay()"
    """
    from core.provider_manager import create_mock_providers
    count = create_mock_providers()
    logger.info(f'🌱 Seeded {count} mock providers')
    return {'seeded': count}
