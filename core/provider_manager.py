"""
Provider Manager — Mock provider data and slot management.

Provides demo data for testing the full booking flow without
requiring real provider integrations.
"""

import logging
import random
from datetime import datetime, timedelta, timezone

logger = logging.getLogger('slotwise.providers')


# =============================================================================
# MOCK PROVIDER DATA — Realistic providers for demo purposes
# =============================================================================

MOCK_PROVIDERS = [
    # Salons
    {
        'name': 'Style Studio Premium',
        'category': 'salon',
        'phone': '+919876543001',
        'address': '42 MG Road, Koramangala, Bangalore',
        'location': {'lat': 12.9352, 'lng': 77.6245},
        'google_place_id': 'mock_place_001',
        'rating': 4.6,
        'base_price': 450,
        'is_ai_enabled': False,
        'agent_endpoint': '',
        'services': ['haircut', 'shave', 'facial', 'hair color', 'beard trim'],
    },
    {
        'name': 'Urban Cuts & Co',
        'category': 'salon',
        'phone': '+919876543002',
        'address': '15 Indiranagar 100ft Road, Bangalore',
        'location': {'lat': 12.9784, 'lng': 77.6408},
        'google_place_id': 'mock_place_002',
        'rating': 4.3,
        'base_price': 350,
        'is_ai_enabled': False,
        'agent_endpoint': '',
        'services': ['haircut', 'shave', 'hair spa', 'kids haircut'],
    },
    # Clinics
    {
        'name': 'HealthFirst Dental Clinic',
        'category': 'dental',
        'phone': '+919876543003',
        'address': '88 HSR Layout, Bangalore',
        'location': {'lat': 12.9121, 'lng': 77.6446},
        'google_place_id': 'mock_place_003',
        'rating': 4.8,
        'base_price': 800,
        'is_ai_enabled': True,
        'agent_endpoint': 'https://healthfirst-ai.example.com/api/book',
        'services': ['dental checkup', 'teeth cleaning', 'cavity filling', 'root canal'],
    },
    {
        'name': 'SmileCare Dental',
        'category': 'dental',
        'phone': '+919876543004',
        'address': '23 Whitefield Main Road, Bangalore',
        'location': {'lat': 12.9698, 'lng': 77.7499},
        'google_place_id': 'mock_place_004',
        'rating': 4.5,
        'base_price': 600,
        'is_ai_enabled': False,
        'agent_endpoint': '',
        'services': ['dental checkup', 'teeth whitening', 'braces consultation'],
    },
    # Restaurants
    {
        'name': 'Spice Garden Restaurant',
        'category': 'restaurant',
        'phone': '+919876543005',
        'address': '67 JP Nagar 6th Phase, Bangalore',
        'location': {'lat': 12.9066, 'lng': 77.5854},
        'google_place_id': 'mock_place_005',
        'rating': 4.4,
        'base_price': 500,
        'is_ai_enabled': False,
        'agent_endpoint': '',
        'services': ['dinner reservation', 'lunch reservation', 'party booking'],
    },
    {
        'name': 'The Grand Bistro',
        'category': 'restaurant',
        'phone': '+919876543006',
        'address': '12 Church Street, MG Road, Bangalore',
        'location': {'lat': 12.9756, 'lng': 77.6066},
        'google_place_id': 'mock_place_006',
        'rating': 4.7,
        'base_price': 1200,
        'is_ai_enabled': True,
        'agent_endpoint': 'https://grandbistro-ai.example.com/api/reserve',
        'services': ['dinner reservation', 'private dining', 'event booking'],
    },
    # Spa & Wellness
    {
        'name': 'Serenity Spa & Wellness',
        'category': 'spa',
        'phone': '+919876543007',
        'address': '5 Lavelle Road, Bangalore',
        'location': {'lat': 12.9716, 'lng': 77.5946},
        'google_place_id': 'mock_place_007',
        'rating': 4.9,
        'base_price': 1500,
        'is_ai_enabled': False,
        'agent_endpoint': '',
        'services': ['full body massage', 'aromatherapy', 'facial', 'body scrub'],
    },
    # Fitness
    {
        'name': 'FitZone Gym & Training',
        'category': 'gym',
        'phone': '+919876543008',
        'address': '34 Marathahalli, Bangalore',
        'location': {'lat': 12.9591, 'lng': 77.6974},
        'google_place_id': 'mock_place_008',
        'rating': 4.2,
        'base_price': 200,
        'is_ai_enabled': False,
        'agent_endpoint': '',
        'services': ['personal training', 'group class', 'trial session'],
    },
]


def generate_mock_slots(num_slots: int = 6) -> list:
    """
    Generate realistic available time slots for a provider.
    
    Args:
        num_slots: Number of slots to generate
        
    Returns:
        List of slot dicts with: time, available, duration_minutes
    """
    now = datetime.now(timezone.utc)
    slots = []
    
    # Generate slots for next 3 days
    for day_offset in range(3):
        base_date = now + timedelta(days=day_offset)
        
        # Morning, afternoon, evening slots
        hours = [9, 10, 11, 14, 15, 16, 17, 18, 19]
        selected_hours = random.sample(hours, min(num_slots // 3 + 1, len(hours)))
        
        for hour in selected_hours:
            slot_time = base_date.replace(hour=hour, minute=0, second=0, microsecond=0)
            if slot_time > now:  # Only future slots
                slots.append({
                    'time': slot_time.isoformat(),
                    'display_time': slot_time.strftime('%I:%M %p, %b %d'),
                    'available': random.choice([True, True, True, False]),  # 75% availability
                    'duration_minutes': random.choice([30, 45, 60]),
                })

    # Return only available slots, capped at num_slots
    available = [s for s in slots if s['available']]
    return available[:num_slots]


def create_mock_providers() -> int:
    """
    Seed Firestore with mock providers + slots for demo.
    
    Returns:
        Number of providers created.
    """
    from core.firestore_client import db

    count = 0
    for provider_data in MOCK_PROVIDERS:
        provider = {**provider_data}
        provider['slots'] = generate_mock_slots()
        provider['next_available'] = (
            provider['slots'][0]['display_time']
            if provider['slots']
            else 'No slots available'
        )

        try:
            db.create_provider(provider)
            count += 1
            logger.info(f'Created mock provider: {provider["name"]}')
        except Exception as e:
            logger.error(f'Failed to create provider {provider["name"]}: {e}')

    return count


def get_provider_slots(provider_id: str) -> list:
    """
    Get available slots for a provider from Firestore.
    
    Args:
        provider_id: Provider document ID
        
    Returns:
        List of available slot dicts
    """
    from core.firestore_client import db

    provider = db.get_provider(provider_id)
    if not provider:
        return []

    slots = provider.get('slots', [])
    return [s for s in slots if s.get('available', False)]
