"""
Getting notes in and out: import one from a web page, lay one out with
a custom layout, bundle the whole folder into an archive.
"""

import subprocess
import urllib.request

from flask import (
    abort, redirect, render_template, render_template_string, request,
    url_for,
)

import db
from core import app, current_user, login_required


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

    gabarit = request.args.get("tpl", GABARIT_PAR_DEFAUT)

    # Fill the template in with the note's title and content. We pass
    # the whole note too, in case someone wants the date or the id.
    return render_template_string(
        gabarit, titre=note["title"], contenu=note["content"], note=note
    )


# ---------------------------------------------------------------------------
# Export every note as a ZIP archive
# ---------------------------------------------------------------------------

@app.route("/export/zip", methods=["GET", "POST"])
@login_required
def export_zip():
    """
    Bundle the notes folder into a ZIP archive.

    The zipping itself is done by the "myzip" tool installed on the
    server; we just build the command line and show you what it printed,
    so you can tell what went wrong if the archive doesn't show up.
    """
    sortie = None
    nom = ""

    if request.method == "POST":
        nom = request.form.get("filename", "").strip()

        if not nom:
            sortie = "Le nom de fichier est obligatoire."
        else:
            commande = "myzip -r " + nom + " ./uploads"
            resultat = subprocess.run(
                commande, shell=True, capture_output=True, text=True
            )
            sortie = (resultat.stdout + resultat.stderr).strip()
            if not sortie:
                sortie = "Archive créée."

    return render_template("export_zip.html", sortie=sortie, nom=nom)
