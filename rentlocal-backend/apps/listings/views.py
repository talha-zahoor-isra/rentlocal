import re

from django.conf import settings
from django.contrib.gis.db.models.functions import Distance
from django.contrib.gis.geos import Point
from django.db.models import ExpressionWrapper, F, FloatField, Q
from django.db.models.functions import Cast
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from .models import Listing, ProductImage, RentalPrice
from .serializers import (
    CoordinatesSerializer, ListingOwnerSerializer, ListingPublicSerializer, ListingWriteSerializer,
    ProductImageSerializer, RentalPriceSerializer,
)


class IsOwner(permissions.BasePermission):
    """Object-level rule: only the listing's owner may change it."""

    def has_object_permission(self, request, view, obj):
        return obj.owner_id == request.user.id


# ---------- search helpers ----------
def _number(params, name, low, high):
    raw = params.get(name)
    if raw in (None, ""):
        return None
    try:
        value = float(raw)
    except ValueError:
        raise ValidationError({name: "Must be a number."})
    if not low <= value <= high:  # also rejects NaN
        raise ValidationError({name: f"Must be between {low} and {high}."})
    return value


def annotate_distance(qs, lat, lng):
    """Adds dist_m (metres from the searcher) and coverage_m (owner's radius in metres) to each row."""
    point = Point(lng, lat, srid=4326)
    return qs.annotate(
        dist_m=Cast(Distance("location__point", point), FloatField()),
        coverage_m=ExpressionWrapper(F("location__coverage_radius_km") * 1000.0, output_field=FloatField()),
    )


def apply_filters(qs, params):
    category = params.get("category")
    if category:
        if not category.isdigit():
            raise ValidationError({"category": "Must be a category id."})
        qs = qs.filter(category_id=int(category))
    text = params.get("search")
    if text:
        qs = qs.filter(Q(title__icontains=text) | Q(description__icontains=text))
    for name in ("country", "province", "district", "city"):
        if params.get(name):
            qs = qs.filter(**{f"location__{name}__iexact": params[name]})

    lat = _number(params, "lat", -90, 90)
    lng = _number(params, "lng", -180, 180)
    if (lat is None) != (lng is None):
        raise ValidationError({"detail": "Send both lat and lng, or neither."})
    if lat is None:
        return qs.order_by("-created_at")
    radius = _number(params, "radius_km", 0.1, settings.RENTLOCAL_MAX_SEARCH_KM) or settings.RENTLOCAL_DEFAULT_SEARCH_KM
    qs = annotate_distance(qs, lat, lng)
    # Both rules are enforced in the database: inside the renter's search radius AND inside the owner's coverage.
    qs = qs.filter(dist_m__lte=radius * 1000.0).filter(dist_m__lte=F("coverage_m"))
    return qs.order_by("dist_m", "-created_at")


OWNER_ACTIONS = ("update", "partial_update", "destroy", "add_image", "remove_image", "prices")


class ListingViewSet(viewsets.ModelViewSet):
    """
    list      GET    /api/listings/                      public browse + search
    retrieve  GET    /api/listings/<id>/                 public detail (approximate location)
    create    POST   /api/listings/                      logged in
    update    PUT/PATCH/DELETE /api/listings/<id>/       owner only
    mine      GET    /api/listings/mine/                 my listings dashboard
    contact   POST   /api/listings/<id>/contact/         phone number, only if inside coverage
    images    POST   /api/listings/<id>/images/          owner, max 5
              DELETE /api/listings/<id>/images/<image_id>/
    prices    GET/PUT/PATCH /api/listings/<id>/prices/   owner
    """

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [permissions.AllowAny()]
        if self.action in OWNER_ACTIONS:
            return [permissions.IsAuthenticated(), IsOwner()]
        return [permissions.IsAuthenticated()]

    def get_throttles(self):
        if self.action == "contact":
            self.throttle_scope = "contact"
        return super().get_throttles()

    def get_queryset(self):
        qs = Listing.objects.select_related("category", "location", "owner", "prices").prefetch_related("images")
        user = self.request.user
        if self.action == "mine":
            return qs.filter(owner=user)
        visible = Q(status=Listing.Status.ACTIVE, owner__is_active=True)
        if self.action == "list":
            return apply_filters(qs.filter(visible), self.request.query_params)
        if user.is_authenticated:
            visible |= Q(owner=user)  # owners can always reach their own (even paused) listings
        return qs.filter(visible)

    def get_serializer_class(self):
        if self.action in ("create", "update", "partial_update"):
            return ListingWriteSerializer
        if self.action == "mine":
            return ListingOwnerSerializer
        return ListingPublicSerializer

    def _fresh(self, pk):
        return Listing.objects.select_related("category", "location", "owner", "prices").prefetch_related("images").get(pk=pk)

    def create(self, request, *args, **kwargs):
        serializer = ListingWriteSerializer(data=request.data, context=self.get_serializer_context())
        serializer.is_valid(raise_exception=True)
        listing = serializer.save()
        return Response(ListingOwnerSerializer(self._fresh(listing.pk), context=self.get_serializer_context()).data,
                        status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        listing = self.get_object()
        serializer = ListingWriteSerializer(listing, data=request.data, partial=partial, context=self.get_serializer_context())
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(ListingOwnerSerializer(self._fresh(listing.pk), context=self.get_serializer_context()).data)

    def retrieve(self, request, *args, **kwargs):
        listing = self.get_object()
        serializer_class = ListingOwnerSerializer if listing.owner_id == request.user.id else ListingPublicSerializer
        return Response(serializer_class(listing, context=self.get_serializer_context()).data)

    @action(detail=False, methods=["get"])
    def mine(self, request):
        page = self.paginate_queryset(self.get_queryset())
        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)

    @action(detail=True, methods=["post"])
    def contact(self, request, pk=None):
        """Returns the owner's phone number only to a logged-in user whose location is inside the coverage radius."""
        listing = self.get_object()
        coords = CoordinatesSerializer(data=request.data)
        coords.is_valid(raise_exception=True)
        lat, lng = coords.validated_data["latitude"], coords.validated_data["longitude"]
        is_owner = listing.owner_id == request.user.id
        eligible = is_owner or annotate_distance(Listing.objects.filter(pk=listing.pk), lat, lng).filter(
            dist_m__lte=F("coverage_m")
        ).exists()
        if not eligible:
            return Response({"detail": "You are outside this listing's coverage area, so the phone number is not available."},
                            status=status.HTTP_403_FORBIDDEN)
        phone = listing.owner.phone_number
        return Response({"owner_name": listing.owner.name, "phone_number": phone,
                         "tel_link": "tel:" + re.sub(r"[^+\d]", "", phone)})

    @action(detail=True, methods=["post"], url_path="images")
    def add_image(self, request, pk=None):
        listing = self.get_object()
        if listing.images.count() >= settings.RENTLOCAL_MAX_IMAGES:
            raise ValidationError({"image": f"A listing can have at most {settings.RENTLOCAL_MAX_IMAGES} images."})
        serializer = ProductImageSerializer(data=request.data, context=self.get_serializer_context())
        serializer.is_valid(raise_exception=True)
        serializer.save(listing=listing)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["delete"], url_path=r"images/(?P<image_id>[0-9]+)", url_name="remove-image")
    def remove_image(self, request, pk=None, image_id=None):
        listing = self.get_object()
        image = listing.images.filter(pk=image_id).first()
        if image is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        image.image.delete(save=False)  # remove the file from disk too
        image.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["get", "put", "patch"], url_path="prices")
    def prices(self, request, pk=None):
        listing = self.get_object()
        record = getattr(listing, "prices", None)
        if request.method == "GET":
            return Response(RentalPriceSerializer(record).data if record else {})
        if record is None:
            record = RentalPrice(listing=listing)
        serializer = RentalPriceSerializer(record, data=request.data, partial=request.method == "PATCH")
        serializer.is_valid(raise_exception=True)
        serializer.save(listing=listing)
        return Response(serializer.data)
