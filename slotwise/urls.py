"""
SlotWise URL Configuration.

Routes:
    /                  → Landing page
    /webhook/          → WhatsApp webhook endpoints
    /api/              → REST API endpoints
    /admin/            → Django admin
"""

from django.contrib import admin
from django.urls import path, include
from core.views import landing_page

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', landing_page, name='landing'),
    path('webhook/', include('whatsapp.urls')),
    path('api/', include('api.urls')),
]
