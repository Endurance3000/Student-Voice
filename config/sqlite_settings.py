from .settings import *
import os
import tempfile

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.path.join(tempfile.gettempdir(), "student_voice_test.sqlite3"),
    }
}
