"""
SlotWise REST API Views.

Endpoints:
    GET  /api/health/              → Health check
    POST /api/providers/register/  → Register a service provider
    GET  /api/bookings/<phone>/    → Get user bookings
    POST /api/auth/verify-token/   → Verify Firebase ID token from landing page
"""

import json
import logging

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

logger = logging.getLogger('slotwise.api')


@require_http_methods(["GET"])
def health_check(request):
    """Health check endpoint for Cloud Run and monitoring."""
    return JsonResponse({
        'status': 'healthy',
        'service': 'SlotWise API',
        'version': '1.0.0',
    })


@csrf_exempt
@require_http_methods(["POST"])
def register_provider(request):
    """Register a new service provider."""
    try:
        data = json.loads(request.body)
        required_fields = ['name', 'category', 'phone']
        
        for field in required_fields:
            if field not in data:
                return JsonResponse(
                    {'error': f'Missing required field: {field}'},
                    status=400
                )

        from core.firestore_client import db
        provider_data = {
            'name': data['name'],
            'category': data['category'].lower(),
            'phone': data['phone'],
            'location': data.get('location', {}),
            'google_place_id': data.get('google_place_id', ''),
            'rating': data.get('rating', 0),
            'agent_endpoint': data.get('agent_endpoint', ''),
            'is_ai_enabled': bool(data.get('agent_endpoint')),
            'slots': data.get('slots', []),
        }

        provider_id = db.create_provider(provider_data)
        return JsonResponse({
            'status': 'created',
            'provider_id': provider_id,
        }, status=201)

    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        logger.error(f'Error registering provider: {e}')
        return JsonResponse({'error': 'Internal server error'}, status=500)


@require_http_methods(["GET"])
def get_bookings(request, phone):
    """Get all bookings for a user by phone number."""
    try:
        from core.firestore_client import db
        from core.utils import normalize_phone_number

        phone = normalize_phone_number(phone)
        bookings = db.get_user_bookings(phone)

        return JsonResponse({
            'phone': phone,
            'bookings': bookings,
            'count': len(bookings),
        })
    except Exception as e:
        logger.error(f'Error fetching bookings: {e}')
        return JsonResponse({'error': 'Internal server error'}, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def verify_firebase_token(request):
    """
    Verify a Firebase ID token sent from the landing page after phone auth.
    Creates or retrieves the user in Firestore.
    """
    try:
        data = json.loads(request.body)
        id_token = data.get('id_token')
        
        if not id_token:
            return JsonResponse({'error': 'Missing id_token'}, status=400)

        import firebase_admin.auth as firebase_auth
        decoded_token = firebase_auth.verify_id_token(id_token)
        phone_number = decoded_token.get('phone_number', '')
        uid = decoded_token.get('uid', '')

        if not phone_number:
            return JsonResponse({'error': 'No phone number in token'}, status=400)

        # Create or get user in Firestore
        from core.firestore_client import db
        user = db.get_or_create_user(phone_number)

        return JsonResponse({
            'status': 'authenticated',
            'phone': phone_number,
            'uid': uid,
            'user': {
                'credits_remaining': user.get('credits_remaining', 0),
                'trial_start': str(user.get('trial_start', '')),
            }
        })

    except firebase_admin.auth.InvalidIdTokenError:
        return JsonResponse({'error': 'Invalid token'}, status=401)
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        logger.error(f'Error verifying token: {e}')
        return JsonResponse({'error': 'Internal server error'}, status=500)
