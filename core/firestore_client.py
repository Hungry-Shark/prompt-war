"""
Firestore Client — Singleton database interface for SlotWise.

Handles all reads/writes to Firestore collections:
    /users/{phone_number}
    /conversations/{phone_number}
    /providers/{provider_id}
    /bookings/{booking_id}
"""

import logging
import uuid
from datetime import datetime, timezone
from typing import Optional

import firebase_admin
from firebase_admin import credentials, firestore
from django.conf import settings

logger = logging.getLogger('slotwise.firestore')


class FirestoreClient:
    """
    Singleton Firestore client with helper methods for all SlotWise collections.
    
    Usage:
        db = FirestoreClient()
        user = db.get_user('+919876543210')
        db.save_booking({...})
    """

    _instance = None
    _db = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._initialize_firebase()
        return cls._instance

    @classmethod
    def _initialize_firebase(cls):
        """Initialize Firebase Admin SDK and Firestore client."""
        try:
            if not firebase_admin._apps:
                if settings.GOOGLE_APPLICATION_CREDENTIALS:
                    cred = credentials.Certificate(settings.GOOGLE_APPLICATION_CREDENTIALS)
                    firebase_admin.initialize_app(cred, {
                        'projectId': settings.FIREBASE_PROJECT_ID,
                    })
                else:
                    # Use Application Default Credentials (Cloud Run)
                    firebase_admin.initialize_app(options={
                        'projectId': settings.FIREBASE_PROJECT_ID,
                    })
            cls._db = firestore.client()
            logger.info('✅ Firestore client initialized successfully')
        except Exception as e:
            logger.error(f'❌ Failed to initialize Firestore: {e}')
            cls._db = None

    @property
    def db(self):
        """Get the Firestore client instance."""
        if self._db is None:
            self._initialize_firebase()
        return self._db

    # =========================================================================
    # USERS COLLECTION
    # =========================================================================

    def get_user(self, phone_number: str) -> Optional[dict]:
        """Retrieve a user profile by phone number."""
        try:
            doc = self.db.collection('users').document(phone_number).get()
            if doc.exists:
                return doc.to_dict()
            return None
        except Exception as e:
            logger.error(f'Error fetching user {phone_number}: {e}')
            return None

    def create_user(self, phone_number: str, name: str = '') -> dict:
        """Create a new user profile."""
        user_data = {
            'phone': phone_number,
            'name': name,
            'uuid': str(uuid.uuid4()),
            'trial_start': datetime.now(timezone.utc),
            'credits_remaining': 10,  # Free trial credits
            'whatsapp_thread_id': None,
            'created_at': datetime.now(timezone.utc),
        }
        self.db.collection('users').document(phone_number).set(user_data)
        logger.info(f'Created user: {phone_number}')
        return user_data

    def get_or_create_user(self, phone_number: str) -> dict:
        """Get existing user or create a new one."""
        user = self.get_user(phone_number)
        if user is None:
            user = self.create_user(phone_number)
        return user

    def update_user(self, phone_number: str, data: dict) -> None:
        """Update user profile fields."""
        self.db.collection('users').document(phone_number).update(data)

    # =========================================================================
    # CONVERSATIONS COLLECTION
    # =========================================================================

    def get_conversation(self, phone_number: str) -> Optional[dict]:
        """Retrieve conversation thread for a user."""
        try:
            doc = self.db.collection('conversations').document(phone_number).get()
            if doc.exists:
                return doc.to_dict()
            return None
        except Exception as e:
            logger.error(f'Error fetching conversation {phone_number}: {e}')
            return None

    def update_conversation(self, phone_number: str, message: str,
                            role: str = 'user', intent: dict = None) -> None:
        """Append a message to the conversation and update intent."""
        conv_ref = self.db.collection('conversations').document(phone_number)
        conv = conv_ref.get()

        message_entry = {
            'role': role,
            'content': message,
            'timestamp': datetime.now(timezone.utc),
        }

        if conv.exists:
            conv_ref.update({
                'messages': firestore.ArrayUnion([message_entry]),
                'last_intent': intent or conv.to_dict().get('last_intent'),
                'updated_at': datetime.now(timezone.utc),
            })
        else:
            conv_ref.set({
                'phone': phone_number,
                'messages': [message_entry],
                'last_intent': intent,
                'thread_id': str(uuid.uuid4()),
                'updated_at': datetime.now(timezone.utc),
                'created_at': datetime.now(timezone.utc),
            })

    # =========================================================================
    # PROVIDERS COLLECTION
    # =========================================================================

    def get_provider(self, provider_id: str) -> Optional[dict]:
        """Retrieve a service provider by ID."""
        try:
            doc = self.db.collection('providers').document(provider_id).get()
            if doc.exists:
                data = doc.to_dict()
                data['id'] = doc.id
                return data
            return None
        except Exception as e:
            logger.error(f'Error fetching provider {provider_id}: {e}')
            return None

    def search_providers(self, category: str = None, limit: int = 10) -> list:
        """Search providers, optionally filtered by category."""
        try:
            query = self.db.collection('providers')
            if category:
                query = query.where('category', '==', category.lower())
            query = query.limit(limit)
            results = []
            for doc in query.stream():
                data = doc.to_dict()
                data['id'] = doc.id
                results.append(data)
            return results
        except Exception as e:
            logger.error(f'Error searching providers: {e}')
            return []

    def create_provider(self, provider_data: dict) -> str:
        """Create a new service provider. Returns the provider ID."""
        provider_id = provider_data.get('id', str(uuid.uuid4()))
        provider_data['created_at'] = datetime.now(timezone.utc)
        self.db.collection('providers').document(provider_id).set(provider_data)
        logger.info(f'Created provider: {provider_data.get("name")} ({provider_id})')
        return provider_id

    # =========================================================================
    # BOOKINGS COLLECTION
    # =========================================================================

    def create_booking(self, booking_data: dict) -> str:
        """Create a new booking. Returns the booking ID."""
        booking_id = str(uuid.uuid4())
        booking_data.update({
            'id': booking_id,
            'status': booking_data.get('status', 'pending'),
            'created_at': datetime.now(timezone.utc),
            'updated_at': datetime.now(timezone.utc),
        })
        self.db.collection('bookings').document(booking_id).set(booking_data)
        logger.info(f'Created booking: {booking_id}')
        return booking_id

    def update_booking(self, booking_id: str, data: dict) -> None:
        """Update booking status or details."""
        data['updated_at'] = datetime.now(timezone.utc)
        self.db.collection('bookings').document(booking_id).update(data)
        logger.info(f'Updated booking {booking_id}: {data.get("status", "updated")}')

    def get_booking(self, booking_id: str) -> Optional[dict]:
        """Retrieve a booking by ID."""
        try:
            doc = self.db.collection('bookings').document(booking_id).get()
            if doc.exists:
                return doc.to_dict()
            return None
        except Exception as e:
            logger.error(f'Error fetching booking {booking_id}: {e}')
            return None

    def get_user_bookings(self, phone_number: str, limit: int = 10) -> list:
        """Get all bookings for a user."""
        try:
            query = (
                self.db.collection('bookings')
                .where('user_phone', '==', phone_number)
                .order_by('created_at', direction=firestore.Query.DESCENDING)
                .limit(limit)
            )
            return [doc.to_dict() for doc in query.stream()]
        except Exception as e:
            logger.error(f'Error fetching bookings for {phone_number}: {e}')
            return []


# Module-level convenience instance
db = FirestoreClient()
