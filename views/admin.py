"""
The back-office: its own sign-in page, and the pages behind it.

The guard itself (admin_required) lives in core.py, next to the other
one, since both are about who gets to see a page.
"""

from flask import redirect, render_template, request, session, url_for

import db
from core import app, admin_required


@app.route("/admin")
def admin():
    """The back-office lives behind its own sign-in page."""
    return redirect(url_for("admin_login"))


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    """
    Sign-in page for the back-office. Only the super_admin account can
    get through, and its password is long and random.
    """
    error = None

    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        # Hash what they typed, then look for the back-office account
        # with that name and that hash.
        hashed = db.hash_password(password)
        query = (
            "SELECT * FROM users WHERE username = '"
            + username
            + "' AND password = '"
            + hashed
            + "' AND role = 'super_admin'"
        )
        conn = db.get_db()
        user = conn.execute(query).fetchone()
        conn.close()

        if user is None:
            error = "Identifiants du back-office invalides."
        else:
            session["admin_id"] = user["id"]
            return redirect(url_for("admin_backoffice"))

    return render_template("admin_login.html", error=error)


@app.route("/admin/logout")
def admin_logout():
    """Leave the back-office without touching the user session."""
    session.pop("admin_id", None)
    return redirect(url_for("admin_login"))


@app.route("/admin/backoffice")
@admin_required
def admin_backoffice():
    """Back-office: every account and every note on the site."""
    conn = db.get_db()
    users = conn.execute(
        "SELECT id, username, display_name, role FROM users ORDER BY id"
    ).fetchall()
    notes = conn.execute(
        "SELECT notes.*, users.username AS author "
        "FROM notes LEFT JOIN users ON users.id = notes.owner_id "
        "ORDER BY notes.created_at DESC"
    ).fetchall()
    conn.close()
    return render_template("admin.html", users=users, notes=notes)
