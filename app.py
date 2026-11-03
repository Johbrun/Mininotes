"""
MiniNotes, a tiny note-taking app built with Flask.

All the routes live in this file. A route is just a Python function
tied to a URL: when the browser asks for that URL, Flask calls the
function and sends whatever it returns back to the browser.

To run it:
    python app.py

Then head to http://localhost:5000 in your browser.
"""

import base64
import hashlib
import os
import pickle
import urllib.request

from flask import (
    Flask, request, redirect, url_for, render_template,
    render_template_string, session, send_file, abort, make_response,
    jsonify,
)

import db


# ---------------------------------------------------------------------------
# Flask setup
# ---------------------------------------------------------------------------

app = Flask(__name__)

# Flask signs the session cookie with this key, so nobody can tamper
# with it from their browser.
app.secret_key = "mininotes-secret-key"

# Where uploaded avatars end up.
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


# ---------------------------------------------------------------------------
# Helpers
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


# What a visitor gets until they pick their own settings.
DEFAULT_PREFS = {"theme": "dark"}


def read_prefs():
    """
    Load the display preferences from the "prefs" cookie.

    The cookie holds the prefs dict, pickled and then base64 encoded
    so it fits in a cookie. See preferences() for the other half.
    """
    raw = request.cookies.get("prefs")
    if not raw:
        return dict(DEFAULT_PREFS)
    try:
        return pickle.loads(base64.b64decode(raw))
    except Exception:
        # Old format, truncated value, whatever: just fall back to the
        # defaults rather than blowing up the page.
        return dict(DEFAULT_PREFS)


@app.context_processor
def inject_prefs():
    """
    Make "prefs" available in every template, so we don't have to
    pass it to each render_template() call by hand.
    """
    return {"prefs": read_prefs()}


def login_required(view):
    """
    Decorator for routes that need a logged-in user. Anyone else gets
    bounced to the login page.

    (Quick refresher: a decorator is a function that wraps another one
    to run some code before or after it. Here we check the user before
    letting the real view run.)
    """
    from functools import wraps

    # @wraps keeps the original function name, which Flask relies on
    # for url_for() to keep working.
    @wraps(view)
    def wrapped(*args, **kwargs):
        if current_user() is None:
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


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
        is_admin = int(request.form.get("is_admin", 0))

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
                    "INSERT INTO users (username, password, is_admin) "
                    "VALUES (?, ?, ?)",
                    (username, db.hash_password(password), is_admin),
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
        query = (
            "SELECT * FROM users WHERE username = '"
            + username
            + "' AND password = '"
            + hashed
            + "'"
        )
        conn = db.get_db()
        user = conn.execute(query).fetchone()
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
    conn.close()
    return render_template(
        "home.html", user=user, own_notes=own_notes, public_notes=public_notes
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
        content = request.form.get("content", "")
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
        content = request.form.get("content", "")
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
    """Delete a note. Same rule as editing: author only."""
    user = current_user()
    conn = db.get_db()
    note = conn.execute(
        "SELECT owner_id FROM notes WHERE id = ?", (note_id,)
    ).fetchone()

    if note is None:
        conn.close()
        abort(404)

    if note["owner_id"] != user["id"]:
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
    Download a note as a plain .txt file.
    """
    conn = db.get_db()
    note = conn.execute(
        "SELECT * FROM notes WHERE id = ?", (note_id,)
    ).fetchone()
    conn.close()

    if note is None:
        abort(404)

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

@app.route("/search")
@login_required
def search():
    """
    Search through your own notes. The search term comes from ?q=...
    in the URL, and we look for it in both titles and content.
    """
    user = current_user()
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


# ---------------------------------------------------------------------------
# Profile and avatar upload
# ---------------------------------------------------------------------------

@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    """
    Profile page, where you can upload an avatar.
    """
    user = current_user()
    message = None

    if request.method == "POST":
        # Uploaded files show up in request.files, not request.form
        file = request.files.get("avatar")
        if file and file.filename:
            # Save it in uploads/ under the name it came with
            filename = file.filename
            save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            file.save(save_path)

            # Remember which file is this user's avatar
            conn = db.get_db()
            conn.execute(
                "UPDATE users SET avatar = ? WHERE id = ?",
                (filename, user["id"]),
            )
            conn.commit()
            conn.close()

            message = "Avatar mis à jour."
            # Reload the user so the page shows the new avatar right away
            user = current_user()

    return render_template("profile.html", user=user, message=message)


@app.route("/uploads/<path:filename>")
def uploads(filename):
    """
    Serve a file from uploads/, mostly the avatars shown on profile
    pages.
    """
    path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    return send_file(path)


# ---------------------------------------------------------------------------
# Admin
# ---------------------------------------------------------------------------

@app.route("/admin")
@login_required
def admin():
    """
    Admin page: lists every user on the site.
    """
    conn = db.get_db()
    users = conn.execute("SELECT id, username, is_admin FROM users").fetchall()
    conn.close()
    return render_template("admin.html", users=users)


# ---------------------------------------------------------------------------
# Import a note from a web page
# ---------------------------------------------------------------------------

@app.route("/note/import", methods=["GET", "POST"])
@login_required
def note_import():
    """
    Create a note from a web page.

    You give it a URL, we fetch whatever is there and save it as the
    content of a new (private) note. Handy for keeping a copy of an
    article or a snippet.
    """
    user = current_user()
    error = None

    if request.method == "POST":
        url = request.form.get("url", "").strip()
        title = request.form.get("title", "").strip()

        if not url:
            error = "L'adresse est obligatoire."
        else:
            try:
                # Grab the page, but only the first 20 KB or so, we
                # don't want to store something huge. The timeout stops
                # a slow site from hanging the request forever.
                with urllib.request.urlopen(url, timeout=5) as reponse:
                    contenu = reponse.read(20000).decode("utf-8", "replace")
            except Exception as exc:
                error = "Impossible de récupérer cette adresse : " + str(exc)
            else:
                # No title given? Use the URL instead.
                conn = db.get_db()
                conn.execute(
                    "INSERT INTO notes (owner_id, title, content, is_public) "
                    "VALUES (?, ?, ?, 0)",
                    (user["id"], title or url, contenu),
                )
                conn.commit()
                conn.close()
                return redirect(url_for("home"))

    return render_template("import_note.html", error=error)


# ---------------------------------------------------------------------------
# Render a note with a custom layout
# ---------------------------------------------------------------------------

# The layout we use when nobody asks for a specific one.
GABARIT_PAR_DEFAUT = (
    "<h1>{{ titre }}</h1>\n"
    "<p>{{ contenu }}</p>\n"
    "<hr>\n"
    "<small>Exporté depuis MiniNotes</small>"
)


@app.route("/note/<int:note_id>/render")
@login_required
def note_render(note_id):
    """
    Show a note using whatever layout you like.

    Pass your own template in ?tpl=... and use {{ titre }} and
    {{ contenu }} where the title and content should go. Without it
    you get GABARIT_PAR_DEFAUT.
    """
    conn = db.get_db()
    note = conn.execute(
        "SELECT * FROM notes WHERE id = ?", (note_id,)
    ).fetchone()
    conn.close()

    if note is None:
        abort(404)

    gabarit = request.args.get("tpl", GABARIT_PAR_DEFAUT)

    # Fill the template in with the note's title and content. We pass
    # the whole note too, in case someone wants the date or the id.
    return render_template_string(
        gabarit, titre=note["title"], contenu=note["content"], note=note
    )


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


# ---------------------------------------------------------------------------
# Display preferences
# ---------------------------------------------------------------------------

@app.route("/preferences", methods=["GET", "POST"])
@login_required
def preferences():
    """
    Display preferences page. Your choice is stored in a cookie so it
    sticks around between visits.
    """
    prefs = read_prefs()
    message = None

    if request.method == "POST":
        prefs["theme"] = request.form.get("theme", "dark")

        # Pickle the prefs and base64 them so they fit in a cookie.
        # read_prefs() does the reverse on the next request.
        cookie = base64.b64encode(pickle.dumps(prefs)).decode("ascii")
        # We need a response object to be able to attach the cookie
        reponse = make_response(
            render_template(
                "preferences.html",
                prefs=prefs,
                message="Préférences enregistrées.",
            )
        )
        reponse.set_cookie("prefs", cookie)
        return reponse

    return render_template("preferences.html", prefs=prefs, message=message)


# ---------------------------------------------------------------------------
# Small JSON API
# ---------------------------------------------------------------------------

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
    """List notes as JSON, newest first."""
    conn = db.get_db()
    rows = conn.execute("SELECT * FROM notes ORDER BY created_at DESC").fetchall()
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


# ---------------------------------------------------------------------------
# Start the app
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # Create the tables on first run. Does nothing if the database is
    # already there.
    db.init_db()
    # Start Flask's built-in web server. host="0.0.0.0" makes it
    # reachable from other machines too, which we need for Docker.
    app.run(host="0.0.0.0", port=5000)
