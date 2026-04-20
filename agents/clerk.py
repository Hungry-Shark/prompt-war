"""
Clerk Agent — Generates booking confirmations and calendar invite links.

Uses Gemini 1.5 Flash to create friendly WhatsApp-formatted messages
and generates Google Calendar deep links for one-click event creation.
"""

import logging
from datetime import datetime, timedelta
from urllib.parse import quote

import google.generativeai as genai
from django.conf import settings

from .prompts import CLERK_SYSTEM_PROMPT

logger = logging.getLogger('agents.clerk')


class ClerkAgent:
    """
    Generates booking confirmations and Google Calendar links.
    """

    def __init__(self):
        genai.configure(api_key=settings.GEMINI_API_KEY)
        self.model = genai.GenerativeModel(
            model_name=settings.GEMINI_MODEL,
            system_instruction=CLERK_SYSTEM_PROMPT,
        )

    def generate_confirmation(self, booking: dict) -> str:
        """
        Generate a WhatsApp-friendly confirmation message.
        
        Args:
            booking: dict with provider_name, service, confirmed_time, price
            
        Returns:
            Formatted confirmation message string.
        """
        try:
            # Generate calendar link
            calendar_link = self.generate_calendar_link(
                provider_name=booking.get('provider_name', 'Service Provider'),
                service=booking.get('service', 'Appointment'),
                confirmed_time=booking.get('confirmed_time', ''),
                duration_minutes=booking.get('duration_minutes', 60),
                location=booking.get('location', ''),
            )
            booking['calendar_link'] = calendar_link

            import json
            prompt = json.dumps(booking)
            response = self.model.generate_content(prompt)
            message = response.text.strip()

            logger.info(f'Generated confirmation for {booking.get("provider_name")}')
            return message

        except Exception as e:
            logger.error(f'Error generating confirmation: {e}')
            return self._fallback_confirmation(booking)

    def generate_calendar_link(self, provider_name: str, service: str,
                                confirmed_time: str, duration_minutes: int = 60,
                                location: str = '') -> str:
        """
        Generate a Google Calendar deep link for one-click event creation.
        
        Uses the Google Calendar URL scheme:
        https://calendar.google.com/calendar/render?action=TEMPLATE&...
        
        Args:
            provider_name: Name of the service provider
            service: Type of service
            confirmed_time: Human-readable time string
            duration_minutes: Duration of the appointment
            location: Address or location name
            
        Returns:
            A Google Calendar event creation URL.
        """
        try:
            # Try to parse the confirmed time
            dt = self._parse_time(confirmed_time)
            if dt is None:
                dt = datetime.now() + timedelta(days=1)  # Default to tomorrow

            end_dt = dt + timedelta(minutes=duration_minutes)

            # Format for Google Calendar URL (YYYYMMDDTHHmmss)
            start_str = dt.strftime('%Y%m%dT%H%M%S')
            end_str = end_dt.strftime('%Y%m%dT%H%M%S')

            title = quote(f'{service} at {provider_name}')
            details = quote(f'Booked via SlotWise\nService: {service}\nProvider: {provider_name}')
            location_encoded = quote(location) if location else ''

            calendar_url = (
                f'https://calendar.google.com/calendar/render?action=TEMPLATE'
                f'&text={title}'
                f'&dates={start_str}/{end_str}'
                f'&details={details}'
                f'&location={location_encoded}'
                f'&sf=true&output=xml'
            )

            return calendar_url

        except Exception as e:
            logger.error(f'Error generating calendar link: {e}')
            return 'https://calendar.google.com'

    def _parse_time(self, time_str: str) -> datetime:
        """Attempt to parse various time string formats."""
        formats = [
            '%I:%M %p, %b %d',
            '%I:%M %p, %b %d, %Y',
            '%Y-%m-%d %H:%M',
            '%Y-%m-%dT%H:%M:%S',
            '%d/%m/%Y %H:%M',
            '%B %d, %Y at %I:%M %p',
        ]
        for fmt in formats:
            try:
                dt = datetime.strptime(time_str, fmt)
                # If no year, assume current year
                if dt.year == 1900:
                    dt = dt.replace(year=datetime.now().year)
                return dt
            except ValueError:
                continue
        return None

    def _fallback_confirmation(self, booking: dict) -> str:
        """Generate a simple confirmation when Gemini fails."""
        provider = booking.get('provider_name', 'Provider')
        service = booking.get('service', 'Appointment')
        time = booking.get('confirmed_time', 'TBD')
        price = booking.get('price', '—')
        calendar_link = booking.get('calendar_link', '')

        return (
            f"✅ Booking Confirmed!\n\n"
            f"🏪 {service} at {provider}\n"
            f"🕐 {time}\n"
            f"💰 ₹{price}\n\n"
            f"📅 Calendar: {calendar_link}\n\n"
            f"Powered by SlotWise ✨"
        )
