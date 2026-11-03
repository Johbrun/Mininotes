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
python app.py
```

L'application est alors accessible sur <http://localhost:5000>.

La base de données est créée automatiquement au premier lancement dans
`data/app.db`, avec un utilisateur de démo :

- identifiant : `admin`
- mot de passe : `admin123`

## Lancer avec Docker

```bash
docker compose up --build
```

L'application est accessible sur <http://localhost:5000>. La base de données
et les fichiers uploadés sont conservés dans les dossiers `data/` et `uploads/`
de votre machine.

## Structure du projet

```
minivuln/
├── app.py              # toutes les routes de l'application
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

- Injection SQL x2 (connexion, recherche)
- Hachage de mot de passe faible (MD5, sans sel)
- Clé secrète codée en dur
- Élévation de privilèges
- Contrôle d'accès cassé x2 (1x IDOR)
- Redirection ouverte
- Traversée de répertoire
- Upload de fichier non restreint
- XSS stockée
- XSS réfléchie
- Absence de protection CSRF
- Fuite de secret
- SSRF (import de note)
- Inclusion de fichier local (import de note)
- Injection de template côté serveur (mise en page d'export)
- Jeton de réinitialisation prédictible
- Énumération d'utilisateurs
- API : accès sans authentification, exposition de données, CORS permissif
- Désérialisation non sûre (cookie de préférences)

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