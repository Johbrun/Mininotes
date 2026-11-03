"""
Every page of MiniNotes, grouped by theme, one module per theme.

    auth.py       sign up, log in, log out, forgotten password
    notes.py      the home page and the notes themselves
    transfert.py  import a note, lay it out, export the archive
    profil.py     profile, avatar, display preferences
    admin.py      the back-office and its own sign-in page
    api.py        the small JSON API

Importing a module is what registers its routes on the application:
that is exactly what the @app.route lines do while the file is read. So
this package only has to import them all in turn, and app.py importing
"views" once is enough to wire up the whole site.
"""

from views import admin, api, auth, notes, profil, transfert  # noqa: F401
