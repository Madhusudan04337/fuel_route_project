import hashlib
import logging
from django.core.cache import cache
from routes.models import RouteCache
from routes.services.routing import RoutingService, RoutingServiceError
from routes.services.fuel_stops import FuelStopService
from routes.services.cost import CostCalculator

logger = logging.getLogger(__name__)

class RouteOrchestrator:
    """
    Coordinates the routing, fuel stop discovery, and cost calculation workflow.
    Implements multi-layer caching (Memory/Redis + Database).
    """

    @classmethod
    def run(cls, start_city: str, end_city: str) -> dict:
        """
        Executes the full fuel-route optimization workflow.
        """
        # 1. Generate cache key based on start and end cities
        clean_start = start_city.lower().strip()
        clean_end = end_city.lower().strip()
        cache_key = hashlib.md5(f"{clean_start}|{clean_end}".encode()).hexdigest()

        # 2. Check Django cache (Redis/LocMem)
        try:
            cached_data = cache.get(cache_key)
            if cached_data:
                cached_data["cached"] = True
                return cached_data
        except Exception as e:
            logger.warning(f"Cache lookup failed, proceeding to next layer: {e}")


        # 3. Check RouteCache model (Persistent Database cache)
        db_cached_data = RouteCache.get_cached(cache_key)
        if db_cached_data:
            db_cached_data["cached"] = True
            # Back-fill Django cache for faster future access
            try:
                cache.set(cache_key, db_cached_data, timeout=3600)
            except Exception:
                pass
            return db_cached_data

        # 4. Geocode start and end points (Let RoutingServiceError propagate)
        start_coords = RoutingService.geocode_city(start_city)
        end_coords = RoutingService.geocode_city(end_city)

        # 5. Get route geometry and waypoints from OSRM
        route_data = RoutingService.get_route(start_coords, end_coords)
        waypoints = route_data["waypoints"]
        total_distance = route_data["total_distance_miles"]
        geometry = route_data["geometry"]

        # 6. Find optimal fuel stops along the waypoints
        raw_stops = FuelStopService.find_stops(waypoints, total_distance)

        # 7. Calculate fuel consumption and costs
        cost_results = CostCalculator.calculate(raw_stops, total_distance)

        # 8. Assemble full response dictionary
        response = {
            "start_city": start_city,
            "end_city": end_city,
            "total_distance_miles": round(total_distance, 2),
            "total_fuel_cost_usd": cost_results["total_fuel_cost_usd"],
            "total_gallons": cost_results["total_gallons"],
            "fuel_stops": cost_results["fuel_stops"],
            "route_geometry": geometry,
            "cached": False
        }

        # 9 & 10. Store in both cache layers
        try:
            cache.set(cache_key, response, timeout=3600)
        except Exception as e:
            logger.warning(f"Failed to set Django cache: {e}")

        RouteCache.set_cached(cache_key, response)

        # 11. Return the final result
        return response
