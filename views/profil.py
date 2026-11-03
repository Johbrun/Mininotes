"""
Everything about the account itself: the profile page, the avatar files
and the display preferences.
"""

import base64
import os
import pickle

from flask import make_response, render_template, request, send_file

import config
import db
from core import app, current_user, login_required, read_prefs


# ---------------------------------------------------------------------------
# Profile and avatar upload
# ---------------------------------------------------------------------------

@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    """
    Profile page: edit your details and upload an avatar.
    """
    user = current_user()
    message = None

    if request.method == "POST":
        if request.form.get("role") == "super_admin":
            return render_template(
                "profile.html",
                user=user,
                message=config.SUPER_ADMIN_FORBIDDEN_MESSAGE,
            ), 403

        conn = db.get_db()

        # Save every field the form sent us. Looking the column names up
        # in the table keeps the UPDATE valid whatever the form grows
        # into, so adding an input to profile.html is enough.
        colonnes = [c["name"] for c in conn.execute("PRAGMA table_info(users)")]
        for champ, valeur in request.form.items():
            if champ in colonnes:
                conn.execute(
                    "UPDATE users SET " + champ + " = ? WHERE id = ?",
                    (valeur, user["id"]),
                )

        # Uploaded files show up in request.files, not request.form
        file = request.files.get("avatar")
        if file and file.filename:
            # Save it in uploads/ under the name it came with
            filename = file.filename
            save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            file.save(save_path)

            # Remember which file is this user's avatar
            conn.execute(
                "UPDATE users SET avatar = ? WHERE id = ?",
                (filename, user["id"]),
            )

        conn.commit()
        conn.close()

        message = "Profil mis à jour."
        # Reload the user so the page shows the new details right away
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
# Display preferences
# ---------------------------------------------------------------------------

@app.route("/preferences", methods=["GET", "POST"])
@login_required
def preferences():
    """
    Display preferences page. Your choice is stored in a cookie so it
    sticks around between visits.

    read_prefs() in core.py is the other half of this: it reads back
    what we write here.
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
