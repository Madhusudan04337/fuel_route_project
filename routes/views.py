import logging
from rest_framework.views import APIView
from rest_framework.response import Response
from django.views.generic import TemplateView
from .serializers import RouteRequestSerializer, RouteResponseSerializer
from .services.orchestrator import RouteOrchestrator
from .services.routing import RoutingServiceError

logger = logging.getLogger(__name__)

class RouteView(APIView):
    """
    API endpoint that calculates the optimal fuel route between two cities.
    """
    def get(self, request):
        # 1. Validate request parameters
        serializer = RouteRequestSerializer(data=request.query_params)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)

        start = serializer.validated_data["start"]
        end = serializer.validated_data["end"]

        try:
            # 2. Run the orchestrator
            result = RouteOrchestrator.run(start, end)
            
            # 3. Serialize and return response
            response_serializer = RouteResponseSerializer(result)
            return Response(response_serializer.data, status=200)

        except RoutingServiceError as e:
            # Handle specific geocoding or OSRM errors
            return Response({
                "error": str(e),
                "code": "routing_error"
            }, status=422)
            
        except Exception as e:
            # Log unexpected errors and return a generic server error
            logger.exception("Unexpected error in RouteView")
            return Response({
                "error": "Internal server error",
                "code": "server_error"
            }, status=500)


class IndexView(TemplateView):
    """
    Serves the frontend application.
    """
    template_name = "routes/index.html"
