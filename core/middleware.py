"""
Core middleware for SlotWise.
"""

import logging

logger = logging.getLogger('slotwise.middleware')


class RequestLoggingMiddleware:
    """Log all incoming requests for debugging webhook issues."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        logger.info(f'{request.method} {request.path} from {request.META.get("REMOTE_ADDR")}')
        response = self.get_response(request)
        logger.info(f'Response: {response.status_code}')
        return response
