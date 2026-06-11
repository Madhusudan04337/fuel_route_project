from django.urls import path
from .views import RouteView, IndexView

urlpatterns = [
    # Frontend view (accessible at root)
    path("", IndexView.as_view(), name="index"),
    
    # API view (prefixed by 'api/' in config/urls.py)
    path("route/", RouteView.as_view(), name="route"),
]
