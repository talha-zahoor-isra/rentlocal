from rest_framework import serializers

from .models import Location


class LocationSerializer(serializers.ModelSerializer):
    """Exact location. Only the creator/owner ever sees this."""

    class Meta:
        model = Location
        fields = ["id", "country", "province", "district", "city", "latitude", "longitude", "coverage_radius_km"]
        read_only_fields = ["id"]


class PublicLocationSerializer(serializers.ModelSerializer):
    """What everyone else sees: area names and coordinates rounded to ~1 km. Never exact."""

    approximate_latitude = serializers.SerializerMethodField()
    approximate_longitude = serializers.SerializerMethodField()

    class Meta:
        model = Location
        fields = [
            "country", "province", "district", "city",
            "approximate_latitude", "approximate_longitude", "coverage_radius_km",
        ]

    def get_approximate_latitude(self, obj):
        return round(obj.latitude, 2)

    def get_approximate_longitude(self, obj):
        return round(obj.longitude, 2)
