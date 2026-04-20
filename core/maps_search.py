"""
Google Maps Search — Find nearby service providers using Places API.

Uses Google Maps Places API (Text Search) to discover providers
based on service type and location.
"""

import logging
from typing import Optional

import googlemaps
from django.conf import settings

logger = logging.getLogger('slotwise.maps')


class MapsSearchClient:
    """
    Google Maps Places API client for provider discovery.
    
    Searches for nearby service providers and returns structured results
    with name, address, rating, place_id, and coordinates.
    """

    def __init__(self):
        self._client = None

    @property
    def client(self):
        """Lazy-init the Google Maps client."""
        if self._client is None:
            if not settings.GOOGLE_MAPS_API_KEY:
                raise ValueError('GOOGLE_MAPS_API_KEY not configured')
            self._client = googlemaps.Client(key=settings.GOOGLE_MAPS_API_KEY)
        return self._client

    def text_search(self, query: str, location: tuple = None,
                    radius: int = 5000) -> list:
        """
        Search for places using a text query.
        
        Args:
            query: Search query (e.g., "haircut salon near Koramangala")
            location: Optional (lat, lng) tuple to bias results
            radius: Search radius in meters (default 5km)
            
        Returns:
            List of provider dicts with: name, address, rating, place_id,
            lat, lng, types, opening_hours
        """
        try:
            params = {'query': query}
            if location:
                params['location'] = location
                params['radius'] = radius

            results = self.client.places(**params)
            places = results.get('results', [])

            providers = []
            for place in places[:10]:  # Cap at 10 results
                provider = {
                    'name': place.get('name', ''),
                    'address': place.get('formatted_address', ''),
                    'rating': place.get('rating', 0),
                    'total_ratings': place.get('user_ratings_total', 0),
                    'google_place_id': place.get('place_id', ''),
                    'lat': place.get('geometry', {}).get('location', {}).get('lat', 0),
                    'lng': place.get('geometry', {}).get('location', {}).get('lng', 0),
                    'types': place.get('types', []),
                    'is_open': place.get('opening_hours', {}).get('open_now', None),
                    'price_level': place.get('price_level', None),
                }
                providers.append(provider)

            # Sort by rating (highest first)
            providers.sort(key=lambda x: x.get('rating', 0), reverse=True)

            logger.info(f'Found {len(providers)} providers for query: "{query}"')
            return providers

        except Exception as e:
            logger.error(f'Google Maps search failed: {e}')
            return []

    def get_place_details(self, place_id: str) -> Optional[dict]:
        """
        Get detailed information about a specific place.
        
        Args:
            place_id: Google Maps place ID
            
        Returns:
            Dict with phone, website, opening_hours, reviews, etc.
        """
        try:
            result = self.client.place(
                place_id=place_id,
                fields=[
                    'name', 'formatted_address', 'formatted_phone_number',
                    'website', 'opening_hours', 'rating', 'review',
                    'price_level', 'geometry'
                ]
            )
            place = result.get('result', {})

            return {
                'name': place.get('name', ''),
                'address': place.get('formatted_address', ''),
                'phone': place.get('formatted_phone_number', ''),
                'website': place.get('website', ''),
                'rating': place.get('rating', 0),
                'opening_hours': place.get('opening_hours', {}).get('weekday_text', []),
                'is_open': place.get('opening_hours', {}).get('open_now', None),
                'reviews': [
                    {
                        'author': r.get('author_name', ''),
                        'rating': r.get('rating', 0),
                        'text': r.get('text', '')[:200],
                    }
                    for r in place.get('reviews', [])[:3]
                ],
            }

        except Exception as e:
            logger.error(f'Place details fetch failed for {place_id}: {e}')
            return None

    def geocode_location(self, address: str) -> Optional[tuple]:
        """
        Convert a location string to lat/lng coordinates.
        
        Args:
            address: Location string (e.g., "Koramangala, Bangalore")
            
        Returns:
            (lat, lng) tuple or None
        """
        try:
            results = self.client.geocode(address)
            if results:
                location = results[0]['geometry']['location']
                return (location['lat'], location['lng'])
            return None
        except Exception as e:
            logger.error(f'Geocoding failed for "{address}": {e}')
            return None


# Module-level instance
maps_client = MapsSearchClient()


def search_nearby_providers(service_type: str, location: str,
                            radius_km: int = 5) -> list:
    """
    High-level function to search for nearby service providers.
    
    Combines geocoding + text search for a complete provider search.
    
    Args:
        service_type: Type of service (e.g., "haircut", "dental")
        location: Location string (e.g., "near Koramangala")
        radius_km: Search radius in kilometers
        
    Returns:
        List of provider dicts sorted by rating
    """
    # Build search query
    query = f'{service_type} {location}'.strip()
    if not query:
        return []

    # Try to geocode the location for better results
    coords = None
    if location:
        clean_location = location.replace('near ', '').replace('in ', '').strip()
        coords = maps_client.geocode_location(clean_location)

    # Search for providers
    providers = maps_client.text_search(
        query=query,
        location=coords,
        radius=radius_km * 1000,
    )

    # Enrich with estimated pricing based on price_level
    price_map = {None: 300, 0: 200, 1: 300, 2: 500, 3: 800, 4: 1500}
    for provider in providers:
        provider['base_price'] = price_map.get(provider.get('price_level'), 400)
        provider['next_available'] = 'Today, 3:00 PM'  # Mock for demo

    return providers
