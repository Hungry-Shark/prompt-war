"""
Calendar Utilities — Google Calendar link and event generation.

Generates Google Calendar deep links for one-click event creation
from booking confirmations sent via WhatsApp.
"""

import logging
from datetime import datetime, timedelta
from urllib.parse import quote

logger = logging.getLogger('slotwise.calendar')


def generate_calendar_link(provider_name: str, service: str,
                           confirmed_time: str, duration_minutes: int = 60,
                           location: str = '', notes: str = '') -> str:
    """
    Generate a Google Calendar event creation URL.
    
    Creates a pre-filled "Add to Calendar" link that opens Google Calendar
    with all booking details filled in.
    
    Args:
        provider_name: Name of the service provider
        service: Type of service booked
        confirmed_time: Confirmed time string
        duration_minutes: Duration of the appointment in minutes
        location: Address or location name
        notes: Additional notes for the event
        
    Returns:
        Google Calendar event creation URL string
    """
    dt = _parse_time_string(confirmed_time)
    if dt is None:
        dt = datetime.now() + timedelta(days=1, hours=2)

    end_dt = dt + timedelta(minutes=duration_minutes)

    # Google Calendar URL format: YYYYMMDDTHHmmss
    start_str = dt.strftime('%Y%m%dT%H%M%S')
    end_str = end_dt.strftime('%Y%m%dT%H%M%S')

    title = f'{service} at {provider_name}'
    details = (
        f'📍 Booked via SlotWise\n'
        f'🏪 Provider: {provider_name}\n'
        f'✂️ Service: {service}\n'
        f'⏰ Duration: {duration_minutes} minutes\n'
    )
    if notes:
        details += f'\n📝 Notes: {notes}'

    params = {
        'action': 'TEMPLATE',
        'text': title,
        'dates': f'{start_str}/{end_str}',
        'details': details,
        'location': location,
        'sf': 'true',
        'output': 'xml',
    }

    query_string = '&'.join(
        f'{k}={quote(str(v))}' for k, v in params.items()
    )

    url = f'https://calendar.google.com/calendar/render?{query_string}'

    logger.debug(f'Generated calendar link for {service} at {provider_name}')
    return url


def generate_ical_event(provider_name: str, service: str,
                        confirmed_time: str, duration_minutes: int = 60,
                        location: str = '') -> str:
    """
    Generate an iCalendar (.ics) event string.
    
    Can be saved as a .ics file and shared for universal calendar support.
    
    Returns:
        iCalendar formatted event string (RFC 5545)
    """
    import uuid

    dt = _parse_time_string(confirmed_time)
    if dt is None:
        dt = datetime.now() + timedelta(days=1, hours=2)

    end_dt = dt + timedelta(minutes=duration_minutes)
    now = datetime.utcnow()

    uid = str(uuid.uuid4())
    start_str = dt.strftime('%Y%m%dT%H%M%S')
    end_str = end_dt.strftime('%Y%m%dT%H%M%S')
    created_str = now.strftime('%Y%m%dT%H%M%SZ')

    ical = (
        'BEGIN:VCALENDAR\r\n'
        'VERSION:2.0\r\n'
        'PRODID:-//SlotWise//Booking//EN\r\n'
        'BEGIN:VEVENT\r\n'
        f'UID:{uid}\r\n'
        f'DTSTART:{start_str}\r\n'
        f'DTEND:{end_str}\r\n'
        f'DTSTAMP:{created_str}\r\n'
        f'SUMMARY:{service} at {provider_name}\r\n'
        f'LOCATION:{location}\r\n'
        f'DESCRIPTION:Booked via SlotWise\\nProvider: {provider_name}\\nService: {service}\r\n'
        'STATUS:CONFIRMED\r\n'
        'END:VEVENT\r\n'
        'END:VCALENDAR\r\n'
    )

    return ical


def _parse_time_string(time_str: str):
    """
    Parse various human-readable and ISO time formats.
    
    Returns:
        datetime object or None if parsing fails
    """
    if not time_str:
        return None

    formats = [
        '%I:%M %p, %b %d',
        '%I:%M %p, %b %d, %Y',
        '%I:%M %p on %b %d, %Y',
        '%Y-%m-%d %H:%M',
        '%Y-%m-%d %H:%M:%S',
        '%Y-%m-%dT%H:%M:%S',
        '%Y-%m-%dT%H:%M:%S%z',
        '%d/%m/%Y %H:%M',
        '%B %d, %Y at %I:%M %p',
        '%b %d at %I:%M %p',
        'Today, %I:%M %p',
        'Tomorrow, %I:%M %p',
    ]

    for fmt in formats:
        try:
            dt = datetime.strptime(time_str, fmt)
            if dt.year == 1900:
                dt = dt.replace(year=datetime.now().year)
            return dt
        except ValueError:
            continue

    # Handle relative strings
    lower = time_str.lower()
    if 'today' in lower:
        return datetime.now().replace(hour=15, minute=0, second=0, microsecond=0)
    if 'tomorrow' in lower:
        return (datetime.now() + timedelta(days=1)).replace(
            hour=15, minute=0, second=0, microsecond=0
        )

    logger.warning(f'Could not parse time string: "{time_str}"')
    return None
