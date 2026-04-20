"""
Core utilities — Helper functions shared across SlotWise.
"""

import re
import logging
from datetime import datetime, timezone

logger = logging.getLogger('slotwise.utils')


def normalize_phone_number(phone: str) -> str:
    """
    Normalize a phone number to E.164 format.
    
    Examples:
        '9876543210'     → '+919876543210'
        '+919876543210'  → '+919876543210'
        '919876543210'   → '+919876543210'
    """
    phone = re.sub(r'[\s\-\(\)]', '', phone)
    if phone.startswith('+'):
        return phone
    if phone.startswith('91') and len(phone) == 12:
        return f'+{phone}'
    if len(phone) == 10:
        return f'+91{phone}'
    return f'+{phone}'


def utc_now() -> datetime:
    """Get current UTC datetime."""
    return datetime.now(timezone.utc)


def format_time_slot(dt: datetime) -> str:
    """Format a datetime into a human-readable time slot string."""
    return dt.strftime('%I:%M %p on %b %d, %Y')


def truncate_text(text: str, max_length: int = 160) -> str:
    """Truncate text to max_length characters, adding ellipsis if needed."""
    if len(text) <= max_length:
        return text
    return text[:max_length - 3] + '...'
