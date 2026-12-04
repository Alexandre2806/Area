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

## Tests et lint

```bash
.venv/bin/pytest
.venv/bin/ruff check .
.venv/bin/ruff format .
```

`ruff check` signale les erreurs, `ruff format` remet le code en forme.

## Variables d'environnement

| Variable | Rôle | Par défaut |
|---|---|---|
| `PORT` | port d'écoute du serveur | `8080` |
