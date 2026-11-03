"""
Settings for MiniNotes, all in one place.

Only plain values live here: no Flask, no database, nothing that runs.
core.py reads them when it builds the application, and the views import
the few they need.
"""

import os


# Flask signs the session cookie with this key, so nobody can tamper
# with it from their browser.
SECRET_KEY = "mininotes-secret-key"

# The session cookie stays readable from JavaScript, so the little
# scripts on the page can tell who is logged in.
SESSION_COOKIE_HTTPONLY = False

# Where uploaded avatars end up. We build an absolute path from this
# file's own folder, so the app works whatever directory it is started
# from.
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")

# What a visitor gets until they pick their own display settings.
DEFAULT_PREFS = {"theme": "dark"}

# The super_admin role can never be set through the app, only directly
# in the database.
SUPER_ADMIN_FORBIDDEN_MESSAGE = (
    "Le rôle super_admin ne peut pas être défini par l'API, "
    "uniquement par la base de données."
)
