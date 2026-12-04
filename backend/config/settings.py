"""
Django settings for the Inventory backend.

These settings are for local development only. Before putting the site on
the internet: set a new SECRET_KEY, set DEBUG = False, and fill in
ALLOWED_HOSTS.
"""
from pathlib import Path
import os
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=True)

SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "django-insecure-dev-only-change-me-before-deploying"
)
DEBUG = os.environ.get("DJANGO_DEBUG", "True") == "True"

ALLOWED_HOSTS = ["localhost", "127.0.0.1", ".vercel.app", ".app.github.dev"]

# IGDB credentials are server-side only; never expose them to the frontend.
IGDB_CLIENT_ID = os.environ.get("IGDB_CLIENT_ID", "")
IGDB_CLIENT_SECRET = os.environ.get("IGDB_CLIENT_SECRET", "")
RESEND_API_KEY = os.environ.get("RESEND_EMAIL_API", "")

INSTALLED_APPS = [
    "config.apps.MongoAdminConfig",
    "config.apps.MongoAuthConfig",
    "config.apps.MongoContentTypesConfig",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django_mongodb_backend",  # MongoDB backend for Django
    # Our app: user accounts and the sign-in / sign-up API
    "accounts",
    "recommendations",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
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

WSGI_APPLICATION = "config.wsgi.application"

# The account database. SQLite stores everything in one file (db.sqlite3)
# next to manage.py, so there is nothing extra to install. Later you can
# switch to PostgreSQL by changing only this block.
DATABASES = {
    "default": {
        "ENGINE": "django_mongodb_backend",
        "HOST": os.environ.get("MONGODB_URI", "mongodb://localhost:27017"),
        "NAME": os.environ.get("MONGODB_NAME", "backlog_tracker"),
    }
}

DATABASE_ROUTERS = ["django_mongodb_backend.routers.MongoRouter"]

MIGRATION_MODULES = {
    "admin": "mongo_migrations.admin",
    "auth": "mongo_migrations.auth",
    "contenttypes": "mongo_migrations.contenttypes",
    "accounts": "mongo_migrations.accounts",
}

# Use our own User model (accounts/models.py) instead of Django's default.
# Doing this at the start of a project is much easier than changing it later.
AUTH_USER_MODEL = "accounts.User"

# Password rules applied when someone creates an account.
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Password reset
# Where the React site lives, used to build the link in reset emails.
FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://localhost:8443")
# Reset links stop working after this many seconds (1 hour).
PASSWORD_RESET_TIMEOUT = 60 * 60
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL","Inventory <onboarding@resend.dev>")
# No email service yet: in development, print emails (including the reset
# link) in the terminal running `python manage.py runserver`.
if DEBUG:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
    
# The React site runs on the Vite dev server (port 8443) and forwards /api
# requests here. Django's CSRF protection needs to trust that address.
CSRF_TRUSTED_ORIGINS = [
    "http://localhost:8443",
    "http://127.0.0.1:8443",
    "https://*.app.github.dev",
    "https://backlog-tracker-capstone-project.vercel.app",
]

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG


LANGUAGE_CODE = "en-us"
TIME_ZONE = "America/New_York"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# Uploaded screenshots and videos (journal/media features)
# Without CLOUDINARY_URL set, they're saved to backend/media/ and Django serves
# them in development. With it set (cloudinary://<api_key>:<api_secret>@<cloud_name>,
# copied from the API Keys page in the Cloudinary console), they go to Cloudinary.
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
if os.environ.get("CLOUDINARY_URL"):
    STORAGES["default"] = {"BACKEND": "accounts.models.CloudinaryMediaStorage"}

# These match Cloudinary's free plan limits (10 MB images, 100 MB videos).
CONTENT_MAX_IMAGE_BYTES = 10 * 1024 * 1024    # 10 MB per screenshot
CONTENT_MAX_VIDEO_BYTES = 100 * 1024 * 1024   # 100 MB per video
CONTENT_USER_QUOTA_BYTES = 1024 * 1024 * 1024  # 1 GB total per account
DEFAULT_AUTO_FIELD = "django_mongodb_backend.fields.ObjectIdAutoField"
