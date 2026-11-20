from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from .health import health

urlpatterns = [
    path("api/health/", health),
    path("admin/", admin.site.urls),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/categories/", include("apps.categories.urls")),
    path("api/locations/", include("apps.locations.urls")),
    path("api/listings/", include("apps.listings.urls")),
]
if settings.DEBUG:  # serve uploaded photos during local development only
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
