# MiniNotes

Application web pour gérer ses notes personnelles. 

L'application est construite en **Python / Flask** avec une base **SQLite** et
des templates **Jinja2**. Le tout tient dans quelques fichiers, sans dépendance
lourde.

## Prérequis

- Python 3.10+ **ou** Docker

## Lancer avec un environnement virtuel (recommandé pour débuter)

```bash
# 1. Créer un environnement virtuel Python
python3 -m venv .venv

# 2. L'activer
#    Sous Linux / macOS :
source .venv/bin/activate
#    Sous Windows (PowerShell) :
#    .venv\Scripts\Activate.ps1

# 3. Installer Flask
pip install -r requirements.txt

# 4. Lancer l'application
python3 app.py
```

L'application est alors accessible sur <http://localhost:5000>.

La base de données est créée automatiquement au premier lancement dans
`data/app.db`, avec un utilisateur de démo :

- identifiant : `admin`
- mot de passe : `admin123`
- rôle : `admin` (il voit donc aussi les notes des autres comptes)

Un compte `super_admin` est également créé pour le back-office.

## Lancer avec Docker

```bash
docker compose up --build
```

L'application est accessible sur <http://localhost:5000>. La base de données
et les fichiers uploadés sont conservés dans les dossiers `data/` et `uploads/`
de votre machine.

## Structure du projet

```
mininotes/
├── app.py              # point d'entrée : assemble et lance l'application
├── config.py           # réglages (clé de session, dossier d'uploads…)
├── core.py             # l'objet application et les helpers partagés
├── views/              # les pages, un module par thème
│   ├── auth.py         #   inscription, connexion, mot de passe oublié
│   ├── notes.py        #   accueil, notes, recherche
│   ├── transfert.py    #   import, mise en page, export d'archive
│   ├── profil.py       #   profil, avatar, préférences d'affichage
│   ├── admin.py        #   back-office et sa page de connexion
│   └── api.py          #   petite API JSON
├── db.py               # fonctions pour parler à la base SQLite
├── schema.sql          # création des tables
├── requirements.txt    # dépendances Python
├── Dockerfile          # image Docker
├── docker-compose.yml  # lancement Docker
├── templates/          # pages HTML (Jinja)
├── static/             # feuille de style CSS
├── uploads/            # avatars uploadés
└── data/               # base SQLite (créée au premier lancement)
```

## Remise à zéro

Pour repartir d'une base vide :

```bash
rm data/app.db
rm uploads/*
```

La base sera recréée au prochain lancement.

## Vulnérabilités à trouver

L'application contient volontairement des vulnérabilités des catégories
suivantes. À vous de les trouver, les exploiter et les documenter.

### Authentification et session

- Injection SQL
- Hachage de mot de passe faible
- Configuration de session non sécurisée
- Secret codé en dur
- Élévation de privilèges
- Mass assignment
- Mécanisme de réinitialisation de mot de passe faible
- Énumération d'utilisateurs

### Contrôle d'accès

- IDOR
- Endpoints sans authentification

### Injection

- Injection SQL
- Injection de commande
- Injection de template côté serveur (SSTI)
- XSS stockée
- XSS réfléchie
- Désérialisation non sûre

### Fichiers et requêtes sortantes

- Traversée de répertoire
- Upload de fichier non restreint
- SSRF
- Inclusion de fichier local (LFI)

### Configuration

- Redirection ouverte
- Absence de protection CSRF
- CORS permissif
- Fuite de secret dans l'historique git

### Bonus

- Absence de limitation des tentatives de connexion
- Attributs de cookie manquants
- Serveur de développement exposé

## Rôles

- `utilisateur` : voit et gère uniquement ses propres notes (valeur par défaut)
- `admin` : voit et supprime aussi les notes des autres
- `super_admin` : accède au back-office

## Scanner

```
# dépendances
pip install pip-audit
pip-audit -r requirements.txt

# code source (SAST) — règles Python, Flask et secrets
pip install semgrep
semgrep scan --config p/python --config p/flask --config p/secrets --exclude data --exclude uploads .

# secrets dans l'historique git (tous les commits)
docker run --rm -v "$PWD:/repo" zricethezav/gitleaks:latest git -v /repo
```