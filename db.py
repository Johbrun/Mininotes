"""
Everything that talks to the SQLite database lives here.

SQLite keeps the whole database in a single file (data/app.db), so
there's no separate database server to install or run.

From app.py you only really need two things:
    - init_db() once at startup, to create the tables if needed
    - get_db() inside a route, to get a connection to work with
"""

import os
import sqlite3
import hashlib

# The database file sits in data/, right next to app.py.
DB_PATH = os.path.join(os.path.dirname(__file__), "data", "app.db")

# schema.sql holds all the CREATE TABLE statements.
SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "schema.sql")


def get_db():
    """
    Open a connection to the database and hand it back.

    We set row_factory to sqlite3.Row so we can write row["username"]
    instead of row[0], which is a lot easier to read. Don't forget to
    close the connection when you're done with it.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password):
    """
    Turn a password into a hex hash.

    We never want plain text passwords sitting in the database, so we
    store this hash instead. At login we hash whatever the user typed
    and compare the two.
    """
    return hashlib.md5(password.encode("utf-8")).hexdigest()


def init_db():
    """
    Set up the database the first time the app runs.

    If data/app.db isn't there yet, we:
      1. make sure the data/ folder exists,
      2. run the CREATE TABLE statements from schema.sql,
      3. add a demo "admin" account,
      4. give it a welcome note.

    If the file already exists we leave it alone, so your data survives
    a restart. Delete the file if you want a fresh start.
    """
    # 1) The data/ folder might not exist on a fresh clone
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

    # Already set up? Nothing to do.
    if os.path.exists(DB_PATH):
        return

    # 2) Read schema.sql and run it in one go
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        schema_sql = f.read()

    conn = get_db()
    conn.executescript(schema_sql)

    # 3) Demo admin account, handy for trying things out
    conn.execute(
        "INSERT INTO users (username, password, is_admin) VALUES (?, ?, ?)",
        ("admin", hash_password("admin123"), 1),
    )

    # 4) A first note, so the home page isn't empty
    conn.execute(
        "INSERT INTO notes (owner_id, title, content) VALUES (?, ?, ?)",
        (0, "Bienvenue", "Ceci est une note  qui est privée 🏴‍☠️"),
    )

    conn.commit()
    conn.close()
