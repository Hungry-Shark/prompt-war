"""
Core views — Landing page and utility views.
"""

from django.shortcuts import render
from django.conf import settings


def landing_page(request):
    """Render the SlotWise landing page with Firebase config for phone auth."""
    context = {
        'firebase_api_key': settings.FIREBASE_API_KEY,
        'firebase_project_id': settings.FIREBASE_PROJECT_ID,
    }
    return render(request, 'landing.html', context)
