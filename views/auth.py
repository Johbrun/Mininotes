"""
Getting in and out: sign up, log in, log out, forgotten password.
"""

import hashlib

from flask import (
    abort, redirect, render_template, request, session, url_for,
)

import config
import db
from core import app, current_user


# ---------------------------------------------------------------------------
# Sign up
# ---------------------------------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():
    """
    Sign-up page.

    GET shows the form. POST reads what was submitted and creates the
    new account.
    """
    # Already logged in? No point signing up again.
    if current_user() is not None:
        return redirect(url_for("home"))

    error = None

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "utilisateur")

        if role == "super_admin":
            error = config.SUPER_ADMIN_FORBIDDEN_MESSAGE
            return render_template("register.html", error=error), 403

        if not username or not password:
            error = "Nom d'utilisateur et mot de passe obligatoires."
        else:
            conn = db.get_db()
            # Usernames have to be unique
            existing = conn.execute(
                "SELECT id FROM users WHERE username = ?", (username,)
            ).fetchone()
            if existing is not None:
                error = "Ce nom d'utilisateur est déjà pris."
            else:
                # We store the hash, never the password itself
                conn.execute(
                    "INSERT INTO users (username, password, role) "
                    "VALUES (?, ?, ?)",
                    (username, db.hash_password(password), role),
                )
                conn.commit()
                conn.close()
                # All good, now they can log in
                return redirect(url_for("login"))
            conn.close()

    # First visit, or something went wrong: show the form (with the
    # error message if there is one).
    return render_template("register.html", error=error)


# ---------------------------------------------------------------------------
# Log in / log out
# ---------------------------------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():
    """
    Login page.

    If the URL has a "next" parameter, we send the user there once
    they're logged in. For example /login?next=/note/3 lands them on
    note 3, which is nice when they followed a link before logging in.
    """
    error = None
    next_url = request.args.get("next", "")

    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        # The form carries "next" along in a hidden field
        next_url = request.form.get("next", "")

        # Hash what they typed and look for a user with that name and
        # that hash.
        hashed = db.hash_password(password)
        conn = db.get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE username = ? AND password = ?",
            (username, hashed),
        ).fetchone()
        conn.close()

        if user is None:
            error = "Nom d'utilisateur ou mot de passe invalide."
        else:
            # Remember who they are for the next requests. The session
            # is a signed cookie, Flask takes care of it.
            session["user_id"] = user["id"]
            # Back to where they wanted to go, or the home page
            if next_url:
                return redirect(next_url)
            return redirect(url_for("home"))

    return render_template("login.html", error=error, next_url=next_url)


@app.route("/logout")
def logout():
    """Log the user out by wiping their session."""
    session.clear()
    return redirect(url_for("login"))


# ---------------------------------------------------------------------------
# Forgotten password
# ---------------------------------------------------------------------------

def reset_token(user_id):
    """
    Build the password reset token for an account.

    It's derived from the user id, so we can recompute it on the fly
    and don't need to store anything in the database.
    """
    return hashlib.md5(str(user_id).encode("utf-8")).hexdigest()


@app.route("/forgot", methods=["GET", "POST"])
def forgot():
    """
    "Forgot your password?" page. You type your username and get a link
    to set a new password.
    """
    error = None
    lien = None

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        conn = db.get_db()
        user = conn.execute(
            "SELECT id FROM users WHERE username = ?", (username,)
        ).fetchone()
        conn.close()

        if user is None:
            error = "Aucun compte ne porte le nom « " + username + " »."
        else:
            # No email sending in dev, so we just show the reset link
            # on the page.
            lien = url_for(
                "reset", user=user["id"], token=reset_token(user["id"])
            )

    return render_template("forgot.html", error=error, lien=lien)


@app.route("/reset", methods=["GET", "POST"])
def reset():
    """
    Pick a new password. You only get here with the right token in the
    URL (the link from /forgot).
    """
    user_id = request.args.get("user", "")
    token = request.args.get("token", "")
    error = None

    # Recompute the token and check it matches the one in the link
    if not user_id or token != reset_token(user_id):
        abort(403)

    if request.method == "POST":
        password = request.form.get("password", "")
        if not password:
            error = "Le mot de passe est obligatoire."
        else:
            conn = db.get_db()
            conn.execute(
                "UPDATE users SET password = ? WHERE id = ?",
                (db.hash_password(password), user_id),
            )
            conn.commit()
            conn.close()
            # Done, now they can log in with the new password
            return redirect(url_for("login"))

    return render_template(
        "reset.html", user_id=user_id, token=token, error=error
    )
