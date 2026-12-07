# Serveur AREA

API REST en Python + FastAPI (choix expliqué dans `docs/tech/backend.md`).

## Lancer en local

Depuis le dossier `server/`, avec Python 3.12 ou plus :

```bash
python -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m app.main
```

Le serveur écoute sur le port 8080, ou sur celui de la variable `PORT`. Ensuite :

- http://localhost:8080/ping répond `{"status": "ok"}` ;
- http://localhost:8080/openapi.json donne la description OpenAPI ;
- http://localhost:8080/docs affiche la page Swagger.

## Base de données

PostgreSQL, adresse dans `DATABASE_URL`. Depuis `server/` :

```bash
.venv/bin/alembic upgrade head
.venv/bin/python -m app.db.seed
```

Comptes de démo (mot de passe `demo1234`) : `demo@area.local` (confirmé), `pending@area.local` (non confirmé).

## Tests et lint

```bash
.venv/bin/pytest
.venv/bin/ruff check .
.venv/bin/ruff format .
```

Les tests utilisent SQLite par défaut. Pour les lancer sur PostgreSQL : `TEST_DATABASE_URL=postgresql+psycopg://... .venv/bin/pytest` (base dédiée, elle est vidée).

`ruff check` signale les erreurs, `ruff format` remet le code en forme.

## Variables d'environnement

| Variable | Rôle | Par défaut |
|---|---|---|
| `PORT` | port d'écoute du serveur | `8080` |
| `DATABASE_URL` | adresse PostgreSQL | `postgresql+psycopg://area:area@localhost:5432/area` |
| `TEST_DATABASE_URL` | base utilisée par les tests | fichier SQLite temporaire |
