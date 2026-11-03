"""
MiniNotes, a tiny note-taking app built with Flask.

This file is only the front door. The code itself is split by theme:

    config.py   the settings: secret key, upload folder, defaults
    core.py     the application object, plus the helpers every page
                needs (current_user, the guards, the preferences)
    db.py       the database: connection, schema, password hashing
    views/      the pages, one module per theme

Importing "views" is what registers every route on the application,
because that is what the @app.route lines inside those modules do.

To run it:
    python app.py

Then head to http://localhost:5000 in your browser.
"""

import db
from core import app
import views  # noqa: F401  (imported for its side effect: the routes)


if __name__ == "__main__":
    # Create the tables on first run. Does nothing if the database is
    # already there.
    db.init_db()
    # Start Flask's built-in web server. host="0.0.0.0" makes it
    # reachable from other machines too, which we need for Docker.
    app.run(host="0.0.0.0", port=5000)
