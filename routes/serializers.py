from rest_framework import serializers

class RouteRequestSerializer(serializers.Serializer):
    """
    Validates input for the route calculation endpoint.
    Expects "City, ST" format.
    """
    start = serializers.CharField(required=True, max_length=200, trim_whitespace=True)
    end = serializers.CharField(required=True, max_length=200, trim_whitespace=True)

    def _validate_location_format(self, value):
        stripped_value = value.strip()
        if not stripped_value:
            raise serializers.ValidationError("Location cannot be empty.")
        if "," not in stripped_value:
            raise serializers.ValidationError("Use format: City, ST — e.g. Chicago, IL")
        return stripped_value

    def validate_start(self, value):
        return self._validate_location_format(value)

    def validate_end(self, value):
        return self._validate_location_format(value)

    def validate(self, data):
        start = data.get("start", "").lower().strip()
        end = data.get("end", "").lower().strip()
        
        if start == end:
            raise serializers.ValidationError({
                "non_field_errors": "Start and end must be different locations"
            })
        return data


class FuelStopSerializer(serializers.Serializer):
    """
    Serializes individual fuel stop information.
    """
    sequence = serializers.IntegerField()
    name = serializers.CharField(required=False, allow_null=True)
    city = serializers.CharField(required=False, allow_null=True)
    state = serializers.CharField(required=False, allow_null=True)
    lat = serializers.FloatField(required=False, allow_null=True)
    lon = serializers.FloatField(required=False, allow_null=True)
    price_per_gallon = serializers.FloatField(source="price", required=False, allow_null=True)
    miles_from_last_stop = serializers.FloatField(required=False, allow_null=True)
    gallons_needed = serializers.FloatField(required=False, allow_null=True)
    stop_cost_usd = serializers.FloatField(required=False, allow_null=True)
    warning = serializers.CharField(required=False, allow_null=True)


class RouteResponseSerializer(serializers.Serializer):
    """
    Serializes the final response from the RouteOrchestrator.
    """
    start = serializers.CharField(source="start_city")
    end = serializers.CharField(source="end_city")
    total_distance_miles = serializers.FloatField()
    total_fuel_cost_usd = serializers.FloatField()
    total_gallons = serializers.FloatField()
    final_leg_miles = serializers.FloatField(required=False)
    final_leg_cost_usd = serializers.FloatField(required=False)
    fuel_stops = FuelStopSerializer(many=True)
    route_geometry = serializers.DictField()
    cached = serializers.BooleanField(default=False)
