from django.contrib import admin

from .models import Location


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ("city", "district", "province", "country", "coverage_radius_km", "created_by")
    list_filter = ("country", "province")
    search_fields = ("city", "district", "province", "country")
    readonly_fields = ("point",)
