"""
A small JSON API, for scripts and integrations rather than browsers.
"""

from flask import abort, jsonify, request

import db
from core import app, current_user, login_required


@app.after_request
def api_cors(reponse):
    """
    Let pages on other sites call our API from the browser. Useful for
    integrations and little scripts.

    This runs after every request, but we only touch the headers for
    URLs under /api/.
    """
    if request.path.startswith("/api/"):
        # Echo back the caller's origin (or * if there isn't one)
        reponse.headers["Access-Control-Allow-Origin"] = request.headers.get(
            "Origin", "*"
        )
        # Lets the browser send the session cookie along
        reponse.headers["Access-Control-Allow-Credentials"] = "true"
    return reponse


@app.route("/api/notes")
@login_required
def api_notes():
    """List your notes as JSON, newest first."""
    user = current_user()
    conn = db.get_db()
    rows = conn.execute(
        "SELECT * FROM notes WHERE owner_id = ? ORDER BY created_at DESC",
        (user["id"],),
    ).fetchall()
    conn.close()
    # sqlite3.Row can't go through jsonify directly, so turn each row
    # into a plain dict first.
    return jsonify([dict(row) for row in rows])


@app.route("/api/notes/<int:note_id>")
def api_note(note_id):
    """Return a single note as JSON."""
    conn = db.get_db()
    row = conn.execute(
        "SELECT * FROM notes WHERE id = ?", (note_id,)
    ).fetchone()
    conn.close()

    if row is None:
        abort(404)

    return jsonify(dict(row))


@app.route("/api/me")
@login_required
def api_me():
    """Return the logged-in user's details as JSON."""
    return jsonify(dict(current_user()))
