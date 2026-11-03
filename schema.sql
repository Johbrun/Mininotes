-- Fichier de création des tables de la base de données.
-- Ce fichier est lu automatiquement par db.py au premier lancement
-- de l'application, pour construire la base SQLite vide.

-- Table des utilisateurs.
-- Chaque utilisateur a un identifiant unique (id), un nom d'utilisateur,
-- un mot de passe, un nom affiché, un rôle, et le chemin vers son avatar.
--
-- Les rôles possibles sont :
--   "utilisateur" : voit et gère uniquement ses propres notes (défaut)
--   "admin"       : voit et supprime aussi les notes des autres
--   "super_admin" : accède au back-office sur /admin/backoffice
CREATE TABLE IF NOT EXISTS users (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    username     TEXT    NOT NULL UNIQUE,
    password     TEXT    NOT NULL,
    display_name TEXT,
    role         TEXT    NOT NULL DEFAULT 'utilisateur',
    avatar       TEXT
);

-- Table des notes.
-- Chaque note appartient à un utilisateur (owner_id), a un titre,
-- un contenu, et une date de création.
CREATE TABLE IF NOT EXISTS notes (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id   INTEGER NOT NULL,
    title      TEXT    NOT NULL,
    content    TEXT    NOT NULL,
    created_at TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    is_public  INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (owner_id) REFERENCES users(id)
);
