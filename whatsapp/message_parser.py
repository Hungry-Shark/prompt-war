"""
WhatsApp Message Parser — Extracts structured data from Meta's webhook payload.

Meta's payload structure is deeply nested. This module extracts:
    - Sender phone number
    - Message text
    - Message type (text, button, interactive)
    - Message ID (for deduplication)
"""

import logging
from typing import Optional

logger = logging.getLogger('slotwise.whatsapp')


def parse_whatsapp_payload(body: dict) -> Optional[dict]:
    """
    Parse the incoming WhatsApp webhook payload from Meta.
    
    Args:
        body: The JSON body from Meta's webhook POST.
        
    Returns:
        Parsed payload dict with keys: phone, message, message_type, message_id
        Returns None if the payload is not a user message (e.g., status update).
    """
    try:
        entry = body.get('entry', [])
        if not entry:
            return None

        changes = entry[0].get('changes', [])
        if not changes:
            return None

        value = changes[0].get('value', {})

        # Check if this is a message (not a status update)
        messages = value.get('messages')
        if not messages:
            return None

        message = messages[0]
        contacts = value.get('contacts', [{}])
        
        # Extract sender info
        sender_phone = message.get('from', '')
        sender_name = contacts[0].get('profile', {}).get('name', '') if contacts else ''

        # Extract message content based on type
        message_type = message.get('type', 'text')
        message_text = ''

        if message_type == 'text':
            message_text = message.get('text', {}).get('body', '')
        elif message_type == 'button':
            message_text = message.get('button', {}).get('text', '')
        elif message_type == 'interactive':
            interactive = message.get('interactive', {})
            if interactive.get('type') == 'button_reply':
                message_text = interactive.get('button_reply', {}).get('title', '')
            elif interactive.get('type') == 'list_reply':
                message_text = interactive.get('list_reply', {}).get('title', '')

        if not message_text:
            logger.debug(f'Unsupported message type: {message_type}')
            return None

        parsed = {
            'phone': sender_phone,
            'name': sender_name,
            'message': message_text,
            'message_type': message_type,
            'message_id': message.get('id', ''),
            'timestamp': message.get('timestamp', ''),
        }

        logger.info(f'Parsed message from {sender_phone}: "{message_text[:50]}..."')
        return parsed

    except (IndexError, KeyError) as e:
        logger.error(f'Error parsing WhatsApp payload: {e}')
        return None
