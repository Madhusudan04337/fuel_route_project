from django.db import models

class FuelStation(models.Model):
    """
    Represents a gas station with fuel price and location data.
    """
    name = models.CharField(max_length=255)
    address = models.CharField(max_length=500, blank=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=50)
    lat = models.FloatField(db_index=True)
    lon = models.FloatField(db_index=True)
    price = models.FloatField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["price"]
        indexes = [
            models.Index(fields=["lat", "lon", "price"], name="lat_lon_price_idx"),
        ]

    def __str__(self):
        return f"{self.name} — {self.city}, {self.state} (${self.price:.3f})"


class RouteCache(models.Model):
    """
    Caches API responses based on a unique key (usually a hash of the route request).
    """
    cache_key = models.CharField(max_length=64, unique=True)
    response = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    @classmethod
    def get_cached(cls, key):
        """
        Retrieves cached response JSON or None.
        """
        try:
            cache_entry = cls.objects.filter(cache_key=key).first()
            return cache_entry.response if cache_entry else None
        except Exception:
            return None

    @classmethod
    def set_cached(cls, key, data):
        """
        Updates or creates a cache entry for a given key.
        """
        cls.objects.update_or_create(
            cache_key=key,
            defaults={"response": data}
        )
