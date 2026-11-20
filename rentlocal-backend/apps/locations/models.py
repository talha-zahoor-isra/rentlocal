from django.conf import settings
from django.contrib.gis.db import models as gis_models
from django.contrib.gis.geos import Point
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Location(models.Model):
    """A place entered by a user. No predefined city list: users type their own."""

    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="locations")
    country = models.CharField(max_length=100)
    province = models.CharField("province / state", max_length=100, blank=True)
    district = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100)
    latitude = models.FloatField(validators=[MinValueValidator(-90), MaxValueValidator(90)])
    longitude = models.FloatField(validators=[MinValueValidator(-180), MaxValueValidator(180)])
    # How far (km) the owner is willing to serve around this point.
    coverage_radius_km = models.FloatField(
        default=10,
        validators=[MinValueValidator(1), MaxValueValidator(getattr(settings, "RENTLOCAL_MAX_COVERAGE_KM", 100))],
    )
    # PostGIS point, filled automatically from latitude/longitude. geography=True -> distances in metres.
    point = gis_models.PointField(geography=True, srid=4326, null=True, blank=True, editable=False)

    class Meta:
        ordering = ["country", "city"]

    def save(self, *args, **kwargs):
        self.point = Point(self.longitude, self.latitude, srid=4326)  # note: x = longitude, y = latitude
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.city}, {self.country}"
