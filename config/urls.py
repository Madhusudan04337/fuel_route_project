from django.urls import path, include
from django.http import JsonResponse

def health_check(request):
    """
    Simple health check endpoint.
    """
    return JsonResponse({
        "status": "ok",
        "service": "fuel-route-api"
    })

urlpatterns = [
    # Health check
    path("health/", health_check, name="health_check"),
    
    # Frontend (Root)
    path("", include("routes.urls")),
    
    # API routes
    path("api/", include("routes.urls")),
]
