"""Settings for the pytest suite."""

from .base import *

DEBUG = False
SECRET_KEY = "pytest-only-secret-key"
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}