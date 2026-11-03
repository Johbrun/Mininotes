"""
The home page and the notes themselves: create, view, edit, delete,
download, search.
"""

import re

from flask import (
    abort, make_response, redirect, render_template, request, url_for,
)

import db
from core import app, current_user, login_required


def nettoyer_contenu(contenu):
    """
    Strip <script> tags out of a note before saving it, so a note can
    carry formatting without carrying code.
    """
    return re.sub("<script>", "", contenu, flags=re.IGNORECASE)


# ---------------------------------------------------------------------------
# Home page
# ---------------------------------------------------------------------------

@app.route("/")
@login_required
def home():
    """
    Home page. Shows two lists: your own notes, and the notes other
    people chose to make public. Newest first in both.
    """
    user = current_user()
    conn = db.get_db()
    own_notes = conn.execute(
        "SELECT * FROM notes WHERE owner_id = ? ORDER BY created_at DESC",
        (user["id"],),
    ).fetchall()
    # Join on users so we can show who wrote each public note. We skip
    # our own, they're already in the first list.
    public_notes = conn.execute(
        "SELECT notes.*, users.username AS author "
        "FROM notes JOIN users ON users.id = notes.owner_id "
        "WHERE notes.is_public = 1 AND notes.owner_id != ? "
        "ORDER BY notes.created_at DESC",
        (user["id"],),
    ).fetchall()

    # The "admin" role gets a view on everybody else's notes.
    other_notes = []
    if user["role"] == "admin":
        other_notes = conn.execute(
            "SELECT notes.*, users.username AS author "
            "FROM notes LEFT JOIN users ON users.id = notes.owner_id "
            "WHERE notes.owner_id != ? "
            "ORDER BY notes.created_at DESC",
            (user["id"],),
        ).fetchall()

    conn.close()
    return render_template(
        "home.html", user=user, own_notes=own_notes,
        public_notes=public_notes, other_notes=other_notes,
    )


# ---------------------------------------------------------------------------
# Notes: create, view, edit, delete, export
# ---------------------------------------------------------------------------

@app.route("/note/new", methods=["GET", "POST"])
@login_required
def note_new():
    """Write a new note."""
    user = current_user()

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = nettoyer_contenu(request.form.get("content", ""))
        # An unchecked checkbox isn't sent at all, hence the "if"
        is_public = 1 if request.form.get("is_public") else 0

        if not title:
            return render_template(
                "new_note.html", error="Le titre est obligatoire."
            )

        conn = db.get_db()
        conn.execute(
            "INSERT INTO notes (owner_id, title, content, is_public) "
            "VALUES (?, ?, ?, ?)",
            (user["id"], title, content, is_public),
        )
        conn.commit()
        conn.close()
        return redirect(url_for("home"))

    return render_template("new_note.html")


@app.route("/note/<int:note_id>")
@login_required
def note_view(note_id):
    """Show a single note."""
    conn = db.get_db()
    note = conn.execute(
        "SELECT * FROM notes WHERE id = ?", (note_id,)
    ).fetchone()
    conn.close()

    if note is None:
        abort(404)

    return render_template("note.html", note=note)


@app.route("/note/<int:note_id>/edit", methods=["GET", "POST"])
@login_required
def note_edit(note_id):
    """Edit a note. Only its author is allowed to."""
    user = current_user()
    conn = db.get_db()
    note = conn.execute(
        "SELECT * FROM notes WHERE id = ?", (note_id,)
    ).fetchone()

    if note is None:
        conn.close()
        abort(404)

    # Not your note, hands off
    if note["owner_id"] != user["id"]:
        conn.close()
        abort(403)

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = nettoyer_contenu(request.form.get("content", ""))
        is_public = 1 if request.form.get("is_public") else 0

        conn.execute(
            "UPDATE notes SET title = ?, content = ?, is_public = ? "
            "WHERE id = ?",
            (title, content, is_public, note_id),
        )
        conn.commit()
        conn.close()
        return redirect(url_for("note_view", note_id=note_id))

    # GET: show the form pre-filled with the current note
    conn.close()
    return render_template("note_edit.html", note=note)


@app.route("/note/<int:note_id>/delete", methods=["POST"])
@login_required
def note_delete(note_id):
    """Delete a note. The author can, and so can an admin."""
    user = current_user()
    conn = db.get_db()
    note = conn.execute(
        "SELECT owner_id FROM notes WHERE id = ?", (note_id,)
    ).fetchone()

    if note is None:
        conn.close()
        abort(404)

    if note["owner_id"] != user["id"] and user["role"] != "admin":
        conn.close()
        abort(403)

    conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("home"))


@app.route("/note/<int:note_id>/export")
@login_required
def note_export(note_id):
    """
    Download a note as a plain .txt file. Author or admin only.
    """
    user = current_user()
    conn = db.get_db()
    note = conn.execute(
        "SELECT * FROM notes WHERE id = ?", (note_id,)
    ).fetchone()
    conn.close()

    if note is None:
        abort(404)

    if note["owner_id"] != user["id"] and user["role"] != "admin":
        abort(403)

    # Title on top, a blank line, then the note itself
    body = "Titre : " + note["title"] + "\n\n" + note["content"]

    # Content-Disposition: attachment is what makes the browser
    # download the file instead of just showing it.
    response = make_response(body)
    response.headers["Content-Type"] = "text/plain; charset=utf-8"
    response.headers["Content-Disposition"] = (
        "attachment; filename=note_" + str(note_id) + ".txt"
    )
    return response


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------

@app.route("/search", methods=["GET", "POST"])
@login_required
def search():
    """
    Search through your own notes, in both titles and content.

    The form posts the search term, so it travels in the request body
    rather than the address bar. A ?q=... in the URL still works, which
    keeps search links shareable.
    """
    user = current_user()
    if request.method == "POST":
        q = request.form.get("q", "")
    else:
        q = request.args.get("q", "")

    results = []
    if q:
        conn = db.get_db()
        # Build the query with the search term dropped straight in,
        # wrapped in % so LIKE matches it anywhere in the text.
        query = (
            "SELECT * FROM notes WHERE owner_id = " + str(user["id"])
            + " AND (title LIKE '%" + q + "%'"
            + " OR content LIKE '%" + q + "%')"
        )
        results = conn.execute(query).fetchall()
        conn.close()

    return render_template("search.html", q=q, results=results)
