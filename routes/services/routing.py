import requests
from django.conf import settings

class RoutingServiceError(Exception):
    """Custom exception for errors during geocoding or route calculation."""
    pass

class RoutingService:
    """
    Handles geocoding via Nominatim and route calculation via OSRM.
    """
    OSRM_BASE_URL = "http://router.project-osrm.org"
    NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
    NOMINATIM_HEADERS = {"User-Agent": "FuelRouteAPI/1.0"}
    REQUEST_TIMEOUT = 10

    @classmethod
    def geocode_city(cls, city_name: str) -> tuple[float, float]:
        """
        Geocodes a city name to (lat, lon) using Nominatim.
        """
        params = {
            "q": f"{city_name},USA",
            "format": "json",
            "limit": 1,
            "countrycodes": "us"
        }
        try:
            response = requests.get(
                cls.NOMINATIM_URL, 
                params=params, 
                headers=cls.NOMINATIM_HEADERS, 
                timeout=cls.REQUEST_TIMEOUT
            )
            response.raise_for_status()
            data = response.json()
            
            if not data:
                raise RoutingServiceError(f"No coordinates found for city: {city_name}")
            
            return float(data[0]["lat"]), float(data[0]["lon"])
        except Exception as e:
            raise RoutingServiceError(f"Geocoding failed for {city_name}: {str(e)}")

    @classmethod
    def get_route(cls, start_coords: tuple[float, float], end_coords: tuple[float, float]) -> dict:
        """
        Calculates a route between two points using OSRM.
        start_coords/end_coords are (lat, lon).
        """
        # OSRM expects coordinates in {lon},{lat} format
        start_lat, start_lon = start_coords
        end_lat, end_lon = end_coords
        
        url = (
            f"{cls.OSRM_BASE_URL}/route/v1/driving/"
            f"{start_lon},{start_lat};{end_lon},{end_lat}"
        )
        params = {
            "overview": "full",
            "geometries": "geojson",
            "steps": "false"
        }

        try:
            response = requests.get(url, params=params, timeout=cls.REQUEST_TIMEOUT)
            response.raise_for_status()
            data = response.json()

            if data.get("code") != "Ok":
                raise RoutingServiceError(f"OSRM Error: {data.get('message', 'Unknown error')}")

            route = data["routes"][0]
            
            # OSRM GeoJSON geometry uses [lon, lat]. 
            # We flip these to (lat, lon) for our internal processing consistency.
            raw_waypoints = route["geometry"]["coordinates"]
            waypoints = [(pt[1], pt[0]) for pt in raw_waypoints]

            # Convert distance from meters to miles
            total_distance_miles = route["distance"] / 1609.34

            return {
                "waypoints": waypoints,
                "total_distance_miles": total_distance_miles,
                "geometry": route["geometry"]
            }
        except Exception as e:
            raise RoutingServiceError(f"Route calculation failed: {str(e)}")
