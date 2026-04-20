"""REST API URL routing."""

from django.urls import path
from . import views

app_name = 'api'

urlpatterns = [
    path('health/', views.health_check, name='health'),
    path('providers/register/', views.register_provider, name='register_provider'),
    path('bookings/<str:phone>/', views.get_bookings, name='get_bookings'),
    path('auth/verify-token/', views.verify_firebase_token, name='verify_token'),
]
