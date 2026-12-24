SECRET_KEY = "offline-rehearsal"
INSTALLED_APPS = ["pilotapp"]
DATABASES = {
    "default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"},
}
MIGRATION_MODULES = {"pilotapp": None}
DEFAULT_AUTO_FIELD = "django.db.models.AutoField"
ROOT_URLCONF = "pilotapp.urls"
USE_TZ = True
TIME_ZONE = "UTC"
ALLOWED_HOSTS = ["testserver"]
