"""Production settings. Use with DJANGO_SETTINGS_MODULE=config.settings_production. Local development keeps using config.settings."""
import os

from django.core.exceptions import ImproperlyConfigured

from .settings import *  # noqa: F401,F403
from .settings import REST_FRAMEWORK, SECRET_KEY, env_list

DEBUG = False

if len(SECRET_KEY) < 50 or SECRET_KEY.lower().startswith(("dev", "replace", "change")):
    raise ImproperlyConfigured("DJANGO_SECRET_KEY must be a unique random string of at least 50 characters.")
if not env_list("DJANGO_ALLOWED_HOSTS") or "*" in env_list("DJANGO_ALLOWED_HOSTS"):
    raise ImproperlyConfigured("Set DJANGO_ALLOWED_HOSTS to your real domain name(s), not '*'.")
if not os.getenv("DB_PASSWORD"):
    raise ImproperlyConfigured("Set DB_PASSWORD.")

REST_FRAMEWORK = {**REST_FRAMEWORK, "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"]}

CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")  # TLS is terminated by the load balancer / nginx
SECURE_SSL_REDIRECT = os.getenv("DJANGO_SECURE_SSL_REDIRECT", "True").lower() == "true"
SECURE_REDIRECT_EXEMPT = [r"^api/health/$"]
SESSION_COOKIE_SECURE = os.getenv("DJANGO_SESSION_COOKIE_SECURE", "True").lower() == "true"
CSRF_COOKIE_SECURE = os.getenv("DJANGO_CSRF_COOKIE_SECURE", "True").lower() == "true"
SECURE_HSTS_SECONDS = int(os.getenv("DJANGO_HSTS_SECONDS", "3600"))  # raise to 31536000 once HTTPS is confirmed
SECURE_HSTS_INCLUDE_SUBDOMAINS = os.getenv("DJANGO_HSTS_INCLUDE_SUBDOMAINS", "False").lower() == "true"
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
