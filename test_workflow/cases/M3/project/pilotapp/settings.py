SECRET_KEY = "local-catalog-fixture"
INSTALLED_APPS = ["pilotapp"]
DEFAULT_AUTO_FIELD = "django.db.models.AutoField"
DATABASES = {
    alias: {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}
    for alias in ("default", "other")
}
