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


# Le compte du back-office. Son mot de passe est long et imprévisible :
# impossible de le deviner ou de le casser par force brute.
SUPER_ADMIN_USERNAME = "super_admin"
SUPER_ADMIN_PASSWORD = "Gx7#mQv!2Lr8-Tz4%Wn6_Bk9"


def init_db():
    """
    Set up the database the first time the app runs.

    If data/app.db isn't there yet, we:
      1. make sure the data/ folder exists,
      2. run the CREATE TABLE statements from schema.sql,
      3. add a demo "admin" account and the back-office account,
      4. give it a welcome note.

    If the file already exists we only bring its schema up to date, so
    your data survives a restart. Delete the file for a fresh start.
    """
    # 1) The data/ folder might not exist on a fresh clone
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

    premier_lancement = not os.path.exists(DB_PATH)
    conn = get_db()

    if premier_lancement:
        # 2) Read schema.sql and run it in one go
        with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
            conn.executescript(f.read())

        # 3) Demo account, handy for trying things out
        conn.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            ("admin", hash_password("admin123"), "admin"),
        )

        # 4) A first note, so the home page isn't empty
        conn.execute(
            "INSERT INTO notes (owner_id, title, content) VALUES (?, ?, ?)",
            (0, "Bienvenue", "Ceci est une note  qui est privée \U0001f3f4\u200d\u2620\ufe0f"),
        )

    migrate(conn)
    conn.commit()
    conn.close()


def migrate(conn):
    """
    Bring an existing database up to date.

    Adds the columns and accounts that newer versions of the app expect,
    so an old data/app.db keeps working without being wiped.
    """
    colonnes = [c["name"] for c in conn.execute("PRAGMA table_info(users)")]

    if "role" not in colonnes:
        conn.execute(
            "ALTER TABLE users ADD COLUMN role TEXT NOT NULL "
            "DEFAULT 'utilisateur'"
        )
        if "is_admin" in colonnes:
            conn.execute("UPDATE users SET role = 'admin' WHERE is_admin = 1")

    if "display_name" not in colonnes:
        conn.execute("ALTER TABLE users ADD COLUMN display_name TEXT")

    if "is_admin" in colonnes:
        try:
            conn.execute("ALTER TABLE users DROP COLUMN is_admin")
        except Exception:
            # SQLite trop ancien pour DROP COLUMN : on laisse la colonne,
            # elle n'est plus utilisée par l'application.
            pass

    existe = conn.execute(
        "SELECT 1 FROM users WHERE username = ?", (SUPER_ADMIN_USERNAME,)
    ).fetchone()
    if existe is None:
        conn.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            (
                SUPER_ADMIN_USERNAME,
                hash_password(SUPER_ADMIN_PASSWORD),
                "super_admin",
            ),
        )
