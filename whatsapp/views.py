"""
WhatsApp Webhook Views — Receives messages from Meta's WhatsApp Business API.

Two endpoints:
    GET  /webhook/whatsapp/ → Verification (echoes hub.challenge)
    POST /webhook/whatsapp/ → Message handler (fires Celery task, returns 200)
"""

import json
import logging

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .message_parser import parse_whatsapp_payload

logger = logging.getLogger('slotwise.whatsapp')


@csrf_exempt
@require_http_methods(["GET", "POST"])
def whatsapp_webhook(request):
    """
    WhatsApp webhook endpoint.
    
    GET: Meta verification challenge — must return hub.challenge within 5s.
    POST: Incoming message — parse, fire Celery task, return 200 immediately.
    """
    if request.method == 'GET':
        return verify_webhook(request)
    else:
        return handle_message(request)


def verify_webhook(request):
    """
    Handle Meta's webhook verification request.
    
    Meta sends: hub.mode, hub.verify_token, hub.challenge
    We must: verify the token and echo back the challenge.
    """
    mode = request.GET.get('hub.mode')
    token = request.GET.get('hub.verify_token')
    challenge = request.GET.get('hub.challenge')

    if mode == 'subscribe' and token == settings.WHATSAPP_VERIFY_TOKEN:
        logger.info('✅ WhatsApp webhook verified successfully')
        return HttpResponse(challenge, status=200)
    else:
        logger.warning(f'❌ Webhook verification failed. Token: {token}')
        return HttpResponse('Forbidden', status=403)


def handle_message(request):
    """
    Handle incoming WhatsApp message.
    
    CRITICAL: Must return 200 within 5 seconds or Meta retries endlessly.
    All real work happens in the Celery background task.
    """
    try:
        body = json.loads(request.body)
        payload = parse_whatsapp_payload(body)

        if payload:
            # Import here to avoid circular imports
            from core.tasks import process_booking_intent
            process_booking_intent.delay(payload)
            logger.info(f'📨 Message queued from {payload.get("phone")}')
        else:
            logger.debug('Received non-message webhook event (status update, etc.)')

    except json.JSONDecodeError:
        logger.error('Invalid JSON in webhook payload')
    except Exception as e:
        logger.error(f'Error processing webhook: {e}')

    # ALWAYS return 200 — even on errors — to prevent Meta retries
    return HttpResponse(status=200)
