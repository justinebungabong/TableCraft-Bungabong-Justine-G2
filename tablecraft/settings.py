import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.getenv("SECRET_KEY")
DEBUG = os.getenv("DEBUG", "False") == "True"

# Comma-separated in .env, e.g. ALLOWED_HOSTS=tablecraft.onrender.com,127.0.0.1
# Do not include scheme or path. On Render, RENDER_EXTERNAL_HOSTNAME is set by the platform.
ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv("ALLOWED_HOSTS", "127.0.0.1,localhost").split(",")
    if host.strip()
]

render_hostname = os.getenv("RENDER_EXTERNAL_HOSTNAME")
if render_hostname and render_hostname not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(render_hostname)

# Comma-separated origins with scheme, e.g. https://tablecraft.onrender.com. No trailing slash.
CSRF_TRUSTED_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in os.getenv("CSRF_TRUSTED_ORIGINS", "").split(",")
    if origin.strip()
]

if render_hostname:
    render_origin = f"https://{render_hostname}"
    if render_origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(render_origin)

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "accounts",
    "dashboard",
    "pos",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "tablecraft.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "tablecraft.wsgi.application"

# Supabase PostgreSQL (No SQLite)
# Supabase's session pooler caps concurrent sessions (observed: 15). Keeping a
# connection open for 10 minutes per worker pins those sessions and eventually
# produces EMAXCONNSESSION. Close connections after each request by default;
# only raise this when running against a dedicated pooler with a higher cap.
def db_conn_max_age():
    """Return a safe connection lifetime for Supabase's session pooler."""
    return max(0, int(os.getenv("DB_CONN_MAX_AGE", "0")))


DB_CONN_MAX_AGE = db_conn_max_age()
DATABASES = {
    "default": dj_database_url.config(
        default=os.getenv("DATABASE_URL"),
        conn_max_age=DB_CONN_MAX_AGE,
        ssl_require=True,
    )
}

# Password validation (keep default AUTH_PASSWORD_VALIDATORS)
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Manila"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = Path(os.getenv("STATIC_ROOT", BASE_DIR / "staticfiles"))
STATICFILES_DIRS = [BASE_DIR / "static"]
MEDIA_URL = "/media/"
MEDIA_ROOT = Path(os.getenv("MEDIA_ROOT", BASE_DIR / "media"))

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
            if "test" in sys.argv
            else "whitenoise.storage.CompressedManifestStaticFilesStorage"
        )
    },
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Render terminates TLS and proxies to the app. Trust only Django's proxy header;
# ALLOWED_HOSTS still constrains accepted hostnames.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True
SECURE_SSL_REDIRECT = (not DEBUG) and "test" not in sys.argv
SESSION_COOKIE_SECURE = (not DEBUG) and "test" not in sys.argv
CSRF_COOKIE_SECURE = (not DEBUG) and "test" not in sys.argv
SECURE_HSTS_SECONDS = max(0, int(os.getenv("SECURE_HSTS_SECONDS", "0")))
X_FRAME_OPTIONS = "DENY"

# Custom User & Auth Redirects
AUTH_USER_MODEL = "accounts.CustomUser"
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "dashboard:index"
LOGOUT_REDIRECT_URL = "accounts:login"


# Order lifecycle settings
ORDER_EXPIRY_MINUTES = 15

# ISS-03: customer ordering (payment gate, KDS, status transitions) is not built.
# Keep the workflow switched off so a reviewer cannot create an order nobody can close.
ORDERING_ENABLED = os.getenv("ORDERING_ENABLED", "False") == "True"

# Uploaded profile photos are validated images served from MEDIA_ROOT.
# Production deployments should use durable object storage for persistence.

# Keep the real database out of the test suite: `manage.py test` runs against an
# in-memory SQLite database instead of the configured DATABASE_URL, and uses an
# ephemeral test-only key when `.env` is absent on a fresh clone.
if "test" in sys.argv:
    SECRET_KEY = SECRET_KEY or "django-test-only-ephemeral-key-not-for-production-use-0123456789"
    DATABASES["default"] = {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}
