"""
WhatsApp Sender — Sends messages via Meta's WhatsApp Business API.

Uses the Graph API v19.0 to send text messages back to users.
"""

import logging

import requests
from django.conf import settings

logger = logging.getLogger('slotwise.whatsapp_sender')

WHATSAPP_API_BASE = 'https://graph.facebook.com/v19.0'


def send_whatsapp_message(to: str, message: str) -> bool:
    """
    Send a text message to a WhatsApp user via Meta's Business API.
    
    Args:
        to: Recipient phone number (without + prefix, e.g., '919876543210')
        message: Text message to send
        
    Returns:
        True if message was sent successfully, False otherwise.
    """
    if not settings.WHATSAPP_ACCESS_TOKEN or not settings.WHATSAPP_PHONE_NUMBER_ID:
        logger.warning('WhatsApp API credentials not configured. Message not sent.')
        logger.info(f'[MOCK] Would send to {to}: {message[:100]}...')
        return True  # Return True in dev mode so flow continues

    url = f'{WHATSAPP_API_BASE}/{settings.WHATSAPP_PHONE_NUMBER_ID}/messages'

    headers = {
        'Authorization': f'Bearer {settings.WHATSAPP_ACCESS_TOKEN}',
        'Content-Type': 'application/json',
    }

    payload = {
        'messaging_product': 'whatsapp',
        'recipient_type': 'individual',
        'to': to,
        'type': 'text',
        'text': {
            'preview_url': True,
            'body': message,
        }
    }

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=10)

        if response.status_code == 200:
            data = response.json()
            message_id = data.get('messages', [{}])[0].get('id', 'unknown')
            logger.info(f'✅ Message sent successfully. ID: {message_id}')
            return True
        else:
            logger.error(
                f'❌ WhatsApp API error {response.status_code}: '
                f'{response.text[:200]}'
            )
            return False

    except requests.exceptions.Timeout:
        logger.error(f'⏰ WhatsApp API timeout sending to {to}')
        return False
    except requests.exceptions.RequestException as e:
        logger.error(f'❌ WhatsApp API request failed: {e}')
        return False


def send_whatsapp_template(to: str, template_name: str, language: str = 'en',
                           components: list = None) -> bool:
    """
    Send a template message via WhatsApp Business API.
    
    Useful for sending the first message to a user (24-hour window rule).
    
    Args:
        to: Recipient phone number
        template_name: Pre-approved template name
        language: Template language code
        components: Template components (header, body params, etc.)
        
    Returns:
        True if message was sent successfully.
    """
    if not settings.WHATSAPP_ACCESS_TOKEN or not settings.WHATSAPP_PHONE_NUMBER_ID:
        logger.warning('WhatsApp API credentials not configured.')
        return True

    url = f'{WHATSAPP_API_BASE}/{settings.WHATSAPP_PHONE_NUMBER_ID}/messages'

    headers = {
        'Authorization': f'Bearer {settings.WHATSAPP_ACCESS_TOKEN}',
        'Content-Type': 'application/json',
    }

    payload = {
        'messaging_product': 'whatsapp',
        'to': to,
        'type': 'template',
        'template': {
            'name': template_name,
            'language': {'code': language},
        }
    }

    if components:
        payload['template']['components'] = components

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        return response.status_code == 200
    except Exception as e:
        logger.error(f'❌ Template message failed: {e}')
        return False
