from rest_framework.views import exception_handler
from rest_framework.exceptions import ValidationError, PermissionDenied
from django.http import Http404
from routes.services.routing import RoutingServiceError

def custom_exception_handler(exc, context):
    """
    Standardizes error responses across the entire API.
    Returns: {"error": str, "code": str, "status": int}
    """
    # Call DRF's default exception handler first to get the standard response object.
    response = exception_handler(exc, context)

    # Initialize response data
    custom_data = {
        "error": "An unexpected error occurred",
        "code": "server_error",
        "status": 500
    }

    if isinstance(exc, ValidationError):
        custom_data["status"] = 400
        custom_data["code"] = "validation_error"
        # Extract the first error message from the dictionary or list
        if isinstance(exc.detail, dict):
            first_key = next(iter(exc.detail))
            error_msg = exc.detail[first_key]
            if isinstance(error_msg, list):
                error_msg = error_msg[0]
            custom_data["error"] = f"{first_key}: {error_msg}"
        else:
            custom_data["error"] = str(exc.detail[0]) if isinstance(exc.detail, list) else str(exc.detail)

    elif isinstance(exc, RoutingServiceError):
        custom_data["status"] = 422
        custom_data["code"] = "routing_error"
        custom_data["error"] = str(exc)

    elif isinstance(exc, Http404):
        custom_data["status"] = 404
        custom_data["code"] = "not_found"
        custom_data["error"] = "The requested resource was not found."

    elif isinstance(exc, PermissionDenied):
        custom_data["status"] = 403
        custom_data["code"] = "forbidden"
        custom_data["error"] = "You do not have permission to perform this action."

    elif response is not None:
        # For other DRF handled exceptions (e.g. Method Not Allowed)
        custom_data["status"] = response.status_code
        custom_data["code"] = getattr(exc, 'default_code', 'error')
        custom_data["error"] = str(exc.detail) if hasattr(exc, 'detail') else str(exc)

    # If DRF didn't handle it (response is None), we return our 500 fallback.
    # Otherwise, update the existing response data.
    if response is not None:
        response.data = custom_data
        response.status_code = custom_data["status"]
        return response
    
    # Fallback for unhandled exceptions
    from rest_framework.response import Response
    return Response(custom_data, status=500)
