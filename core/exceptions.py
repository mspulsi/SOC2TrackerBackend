from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is not None:
        error_code = 'internal_error'
        
        if response.status_code == 400:
            error_code = 'validation_error'
        elif response.status_code == 401:
            error_code = 'authentication_error'
        elif response.status_code == 403:
            error_code = 'authorization_error'
        elif response.status_code == 404:
            error_code = 'not_found'
        elif response.status_code == 429:
            error_code = 'rate_limited'

        if isinstance(response.data, dict) and 'error' not in response.data:
            response.data = {
                'error': error_code,
                'message': str(response.data.get('detail', response.data)),
                'details': response.data if not response.data.get('detail') else None
            }

    return response


class APIException(Exception):
    def __init__(self, error_code, message, details=None, status_code=status.HTTP_400_BAD_REQUEST):
        self.error_code = error_code
        self.message = message
        self.details = details
        self.status_code = status_code
        super().__init__(message)

    def to_response(self):
        data = {
            'error': self.error_code,
            'message': self.message,
        }
        if self.details:
            data['details'] = self.details
        return Response(data, status=self.status_code)
