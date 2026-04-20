"""WhatsApp webhook URL routing."""

from django.urls import path
from . import views

app_name = 'whatsapp'

urlpatterns = [
    path('whatsapp/', views.whatsapp_webhook, name='webhook'),
]
