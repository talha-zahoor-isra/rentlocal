import math

from django.db import transaction
from rest_framework import serializers

from apps.locations.models import Location
from apps.locations.serializers import LocationSerializer, PublicLocationSerializer

from .models import Listing, ProductImage, RentalPrice

PRICE_FIELDS = ("hourly_price", "daily_price", "weekly_price", "monthly_price")
NO_PRICE_MSG = "Provide at least one rental price (hourly, daily, weekly or monthly)."


class RentalPriceSerializer(serializers.ModelSerializer):
    class Meta:
        model = RentalPrice
        fields = list(PRICE_FIELDS)

    def validate(self, attrs):
        # Standalone use (the /prices/ endpoint): merge with the stored values, then require one price.
        # When nested inside a listing, the listing serializer does this check itself.
        if self.parent is None:
            merged = {f: attrs[f] if f in attrs else getattr(self.instance, f, None) for f in PRICE_FIELDS}
            if all(v is None for v in merged.values()):
                raise serializers.ValidationError(NO_PRICE_MSG)
        return attrs


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ["id", "image", "created_at"]
        read_only_fields = ["id", "created_at"]


class ListingPublicSerializer(serializers.ModelSerializer):
    """What anyone sees. No phone number, no exact coordinates, no email."""

    category_name = serializers.CharField(source="category.name", read_only=True)
    owner_name = serializers.CharField(source="owner.name", read_only=True)
    location = PublicLocationSerializer(read_only=True)
    prices = RentalPriceSerializer(read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    distance_km = serializers.SerializerMethodField()

    class Meta:
        model = Listing
        fields = [
            "id", "title", "description", "category", "category_name", "owner_name",
            "location", "prices", "images", "status", "created_at", "distance_km",
        ]

    def get_distance_km(self, obj):
        d = getattr(obj, "dist_m", None)  # only present when the search sent lat/lng
        if d is None:
            return None
        return math.ceil(d / 500) / 2  # rounded UP to 0.5 km so repeated searches cannot pinpoint the owner


class ListingOwnerSerializer(ListingPublicSerializer):
    """For the owner only: exact location included."""

    location = LocationSerializer(read_only=True)

    class Meta(ListingPublicSerializer.Meta):
        fields = [f for f in ListingPublicSerializer.Meta.fields if f != "distance_km"] + ["updated_at"]


class ListingWriteSerializer(serializers.ModelSerializer):
    prices = RentalPriceSerializer()

    class Meta:
        model = Listing
        fields = ["id", "title", "description", "category", "location", "status", "prices"]
        read_only_fields = ["id"]

    def validate_location(self, value):
        if value.created_by_id != self.context["request"].user.id:
            raise serializers.ValidationError("You can only use your own locations.")
        return value

    @staticmethod
    def _require_one_price(values):
        if all(values.get(f) is None for f in PRICE_FIELDS):
            raise serializers.ValidationError({"prices": [NO_PRICE_MSG]})

    @transaction.atomic
    def create(self, validated_data):
        prices = validated_data.pop("prices")
        self._require_one_price(prices)
        listing = Listing.objects.create(owner=self.context["request"].user, **validated_data)
        RentalPrice.objects.create(listing=listing, **prices)
        return listing

    @transaction.atomic
    def update(self, instance, validated_data):
        prices = validated_data.pop("prices", None)
        for key, value in validated_data.items():
            setattr(instance, key, value)
        instance.save()
        if prices is not None:
            record, _ = RentalPrice.objects.get_or_create(listing=instance, defaults={"daily_price": None})
            for key, value in prices.items():
                setattr(record, key, value)
            self._require_one_price({f: getattr(record, f) for f in PRICE_FIELDS})
            record.save()
        return instance


class CoordinatesSerializer(serializers.Serializer):
    latitude = serializers.FloatField(min_value=-90, max_value=90)
    longitude = serializers.FloatField(min_value=-180, max_value=180)
