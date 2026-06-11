class CostCalculator:
    """
    Calculates fuel consumption and costs for a given route and set of fuel stops.
    """
    MPG = 10

    @classmethod
    def calculate(cls, fuel_stops: list[dict], total_distance_miles: float) -> dict:
        """
        Enriches fuel stops with cost data and calculates totals.
        """
        if not fuel_stops:
            return {
                "total_fuel_cost_usd": 0.00,
                "total_gallons": round(total_distance_miles / cls.MPG, 2),
                "no_stops_needed": True,
                "fuel_stops": []
            }

        total_stop_cost = 0.0
        sum_miles_covered_by_stops = 0.0

        # 1. Calculate cost for each identified stop
        for stop in fuel_stops:
            # Skip warning entries that aren't actual stations
            if "price" not in stop:
                continue
                
            miles = stop["miles_from_last_stop"]
            gallons = miles / cls.MPG
            cost = round(gallons * stop["price"], 2)
            
            stop["gallons_needed"] = round(gallons, 2)
            stop["stop_cost_usd"] = cost
            
            total_stop_cost += cost
            sum_miles_covered_by_stops += miles

        # 2. Calculate the final leg cost (from the last stop to the destination)
        final_leg_miles = total_distance_miles - sum_miles_covered_by_stops
        
        # Get the price from the last valid station stop
        last_valid_stop = next((s for s in reversed(fuel_stops) if "price" in s), None)
        last_price = last_valid_stop["price"] if last_valid_stop else 0.0
        
        final_leg_cost_usd = round((final_leg_miles / cls.MPG) * last_price, 2)

        return {
            "total_fuel_cost_usd": round(total_stop_cost + final_leg_cost_usd, 2),
            "total_gallons": round(total_distance_miles / cls.MPG, 2),
            "fuel_stops": fuel_stops,
            "final_leg_miles": round(final_leg_miles, 2),
            "final_leg_cost_usd": final_leg_cost_usd
        }
