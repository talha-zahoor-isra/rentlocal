from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.db.models.signals import post_delete
from django.dispatch import receiver


def validate_image_size(f):
    limit_mb = settings.RENTLOCAL_MAX_IMAGE_MB  # read at call time so tests can change it
    if f.size > limit_mb * 1024 * 1024:
        raise ValidationError(f"Image is too large. The maximum size is {limit_mb} MB.")


class Listing(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        PAUSED = "paused", "Paused"
        RENTED = "rented", "Rented out"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="listings")
    title = models.CharField(max_length=80)
    description = models.TextField()
    category = models.ForeignKey("categories.Category", on_delete=models.PROTECT, related_name="listings")
    location = models.ForeignKey("locations.Location", on_delete=models.PROTECT, related_name="listings")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class RentalPrice(models.Model):
    """One price record per listing. At least one of the four prices must be set."""

    listing = models.OneToOneField(Listing, on_delete=models.CASCADE, related_name="prices")
    _money = dict(max_digits=10, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(Decimal("0.01"))])
    hourly_price = models.DecimalField(**_money)
    daily_price = models.DecimalField(**_money)
    weekly_price = models.DecimalField(**_money)
    monthly_price = models.DecimalField(**_money)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(hourly_price__isnull=False) | Q(daily_price__isnull=False)
                | Q(weekly_price__isnull=False) | Q(monthly_price__isnull=False),
                name="at_least_one_rental_price",
            )
        ]

    def clean(self):
        if all(getattr(self, f) is None for f in ("hourly_price", "daily_price", "weekly_price", "monthly_price")):
            raise ValidationError("Provide at least one rental price (hourly, daily, weekly or monthly).")

    def __str__(self):
        return f"Prices for {self.listing_id}"


class ProductImage(models.Model):
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(
        upload_to="listings/%Y/%m/",
        validators=[FileExtensionValidator(["jpg", "jpeg", "png", "webp"]), validate_image_size],
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def clean(self):
        self._check_limit()

    def _check_limit(self):
        if self._state.adding and self.listing_id:
            if ProductImage.objects.filter(listing_id=self.listing_id).count() >= settings.RENTLOCAL_MAX_IMAGES:
                raise ValidationError(f"A listing can have at most {settings.RENTLOCAL_MAX_IMAGES} images.")

    def save(self, *args, **kwargs):
        self._check_limit()  # enforced here too, so no code path can exceed the limit
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Image {self.pk} of listing {self.listing_id}"


@receiver(post_delete, sender=ProductImage)
def delete_image_file(sender, instance, **kwargs):
    """Deleting an image row (directly or through a deleted listing) also removes the file from storage."""
    if instance.image:
        instance.image.delete(save=False)
