from django.contrib import admin

from .models import Listing, ProductImage, RentalPrice


class RentalPriceInline(admin.StackedInline):
    model = RentalPrice
    max_num = 1
    min_num = 1
    can_delete = False


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    max_num = 5  # same limit as the API


@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "category", "location", "status", "created_at")
    list_filter = ("status", "category")
    search_fields = ("title", "description", "owner__email")
    inlines = [RentalPriceInline, ProductImageInline]
