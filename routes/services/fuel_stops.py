import math
from routes.models import FuelStation

class FuelStopService:
    """
    Identifies optimal fuel stops along a route based on range and price.
    """
    MAX_RANGE_MILES = 500
    STOP_TRIGGER_MILES = 400
    SEARCH_RADIUS_MILES = 50
    BOUNDING_BOX_DEGREES = 0.75

    @staticmethod
    def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """
        Calculates the great-circle distance between two points on Earth in miles.
        """
        R = 3958.8  # Earth radius in miles
        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        dphi = math.radians(lat2 - lat1)
        dlambda = math.radians(lon2 - lon1)

        a = (math.sin(dphi / 2) ** 2 +
             math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return R * c

    @classmethod
    def find_stops(cls, waypoints: list[tuple[float, float]], total_distance_miles: float) -> list[dict]:
        """
        Walks waypoints and identifies fuel stops when range is low.
        """
        results = []
        accumulated_miles = 0.0
        last_stop_miles = 0.0
        
        for i in range(1, len(waypoints)):
            prev_lat, prev_lon = waypoints[i - 1]
            curr_lat, curr_lon = waypoints[i]
            
            segment_dist = cls.haversine(prev_lat, prev_lon, curr_lat, curr_lon)
            accumulated_miles += segment_dist
            
            if accumulated_miles >= cls.STOP_TRIGGER_MILES:
                # Attempt to find the cheapest station near current coordinates
                station = cls._find_cheapest_station(curr_lat, curr_lon)
                
                # Retry once with expanded radius if none found
                if not station:
                    station = cls._find_cheapest_station(curr_lat, curr_lon, radius=cls.SEARCH_RADIUS_MILES + 25)

                if station:
                    results.append({
                        "sequence": len(results) + 1,
                        "name": station.name,
                        "city": station.city,
                        "state": station.state,
                        "lat": station.lat,
                        "lon": station.lon,
                        "price": station.price,
                        "miles_from_last_stop": round(accumulated_miles, 2)
                    })
                    accumulated_miles = 0.0  # Reset range after fueling
                else:
                    results.append({
                        "sequence": len(results) + 1,
                        "warning": f"No station found near mile {round(last_stop_miles + accumulated_miles, 2)}"
                    })
                    # We don't reset accumulated_miles here because we didn't refuel
            
            last_stop_miles += segment_dist

        return results

    @classmethod
    def _find_cheapest_station(cls, lat: float, lon: float, radius: float = SEARCH_RADIUS_MILES) -> FuelStation | None:
        """
        Finds the cheapest station within a specific radius.
        """
        # Bounding box pre-filter reduces scan from 8000+ rows to ~20-50 
        # before Python Haversine — no PostGIS needed.
        bbox_limit = cls.BOUNDING_BOX_DEGREES
        if radius > cls.SEARCH_RADIUS_MILES:
            bbox_limit += 0.25 # Expand bbox if radius was expanded

        stations = FuelStation.objects.filter(
            lat__gte=lat - bbox_limit,
            lat__lte=lat + bbox_limit,
            lon__gte=lon - bbox_limit,
            lon__lte=lon + bbox_limit
        )

        candidates = []
        for station in stations:
            dist = cls.haversine(lat, lon, station.lat, station.lon)
            if dist <= radius:
                candidates.append(station)

        if not candidates:
            return None

        # Return the station with the minimum price
        return min(candidates, key=lambda s: s.price)
