"""
The application object, and the handful of helpers every page needs.

This module is the trunk the rest of the code hangs from. It builds the
Flask application, then offers:

    current_user()      who is logged in, if anyone
    login_required      guard for the pages that need an account
    admin_required      guard for the back-office
    read_prefs()        the display preferences

Nothing here imports the views, so every module under views/ can import
this one without any circular import.
"""

import base64
import pickle
from functools import wraps

from flask import Flask, redirect, request, session, url_for

import config
import db


app = Flask(__name__)

# Flask looks for its own settings under these names, so we copy them
# over from config.py. The comment next to each one over there says why
# it is set the way it is.
app.secret_key = config.SECRET_KEY
app.config["SESSION_COOKIE_HTTPONLY"] = config.SESSION_COOKIE_HTTPONLY
app.config["UPLOAD_FOLDER"] = config.UPLOAD_FOLDER


# ---------------------------------------------------------------------------
# Who is logged in
# ---------------------------------------------------------------------------

def current_user():
    """
    Return the logged-in user, or None if nobody's logged in.

    At login we drop a "user_id" into the session (a cookie Flask
    manages for us). Here we just read it back and fetch the matching
    row from the users table.
    """
    user_id = session.get("user_id")
    if user_id is None:
        return None
    conn = db.get_db()
    user = conn.execute(
        "SELECT * FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    conn.close()
    return user


# ---------------------------------------------------------------------------
# Guards
# ---------------------------------------------------------------------------

def login_required(view):
    """
    Decorator for routes that need a logged-in user. Anyone else gets
    bounced to the login page.

    (Quick refresher: a decorator is a function that wraps another one
    to run some code before or after it. Here we check the user before
    letting the real view run.)
    """
    # @wraps keeps the original function name, which Flask relies on
    # for url_for() to keep working.
    @wraps(view)
    def wrapped(*args, **kwargs):
        if current_user() is None:
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    """
    Guard for the back-office. The regular user session is not enough:
    you have to sign in again on /admin/login.
    """
    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("admin_id") is None:
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)

    return wrapped


# ---------------------------------------------------------------------------
# Display preferences
# ---------------------------------------------------------------------------

def read_prefs():
    """
    Load the display preferences from the "prefs" cookie.

    The cookie holds the prefs dict, pickled and then base64 encoded
    so it fits in a cookie. See views/profil.py for the other half.
    """
    raw = request.cookies.get("prefs")
    if not raw:
        return dict(config.DEFAULT_PREFS)
    try:
        return pickle.loads(base64.b64decode(raw))
    except Exception:
        # Old format, truncated value, whatever: just fall back to the
        # defaults rather than blowing up the page.
        return dict(config.DEFAULT_PREFS)


@app.context_processor
def inject_prefs():
    """
    Make "prefs" available in every template, so we don't have to
    pass it to each render_template() call by hand.
    """
    return {"prefs": read_prefs()}
