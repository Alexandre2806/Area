# Serveur AREA

API REST en Python + FastAPI (choix expliqué dans `docs/tech/backend.md`).

## Lancer en local

Depuis le dossier `server/`, avec Python 3.12 ou plus :

```bash
python -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
export JWT_SECRET=$(python -c "import secrets; print(secrets.token_urlsafe(32))")
export TOKEN_ENCRYPTION_KEY=$(python -c "import base64, os; print(base64.urlsafe_b64encode(os.urandom(32)).decode())")
.venv/bin/python -m app.main
```

Le serveur écoute sur le port 8080, ou sur celui de la variable `PORT`. Ensuite :

- http://localhost:8080/ping répond `{"status": "ok"}` ;
- http://localhost:8080/openapi.json donne la description OpenAPI ;
- http://localhost:8080/docs affiche la page Swagger.

## Lancer avec Docker

Depuis le dossier `server/` :

```bash
docker build -t area-server .
docker run -p 8080:8080 -e DATABASE_URL=postgresql+psycopg://area:area@host.docker.internal:5432/area area-server
```

Au démarrage, le conteneur applique les migrations (`alembic upgrade head`), puis lance le serveur. Il a besoin de `DATABASE_URL` pour joindre PostgreSQL, et vérifie lui-même qu'il répond sur `/ping` (état `healthy` dans `docker ps`).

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
| `JWT_SECRET` | clé de signature des tokens, 32 caractères minimum (obligatoire) | aucune |
| `TOKEN_ENCRYPTION_KEY` | clé AES-256-GCM des tokens Google et Discord, 32 octets en base64 (obligatoire) | aucune |
| `ACCESS_TOKEN_MINUTES` | durée du token d'accès | `15` |
| `REFRESH_TOKEN_DAYS` | durée du refresh token | `7` |
| `CONFIRM_TOKEN_HOURS` | durée du lien de confirmation | `24` |
| `PUBLIC_URL` | adresse du serveur dans le lien de confirmation | `http://localhost:<PORT>` |
| `SMTP_HOST` / `SMTP_PORT` | serveur d'envoi des mails (Mailpit en dev) | `localhost` / `1025` |
| `MAIL_FROM` | expéditeur des mails | `AREA <no-reply@area.local>` |
| `RATE_LIMIT_ATTEMPTS` / `RATE_LIMIT_SECONDS` | tentatives permises par IP et par email sur inscription et connexion | `5` / `60` |
| `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` | app OAuth Google | aucune (service désactivé) |
| `DISCORD_CLIENT_ID` / `DISCORD_CLIENT_SECRET` | app OAuth Discord | aucune (service désactivé) |
| `DISCORD_BOT_TOKEN` | token du bot Discord (réactions Discord) | aucune |
| `OAUTH_RETURN_ORIGINS` | origines exactes où le callback OAuth peut renvoyer, séparées par des virgules | `http://localhost:8081,http://localhost:5173,area://oauth` |
| `OAUTH_STATE_MINUTES` | durée du `state` OAuth | `10` |
| `HOOKS_ENABLED` | lance les hooks avec le serveur (`true` / `false`) | `true` |
| `HOOKS_POLL_SECONDS` | intervalle entre deux passages des hooks, moins de 60 pour le Timer | `20` |
| `TIMEZONE` | fuseau horaire du Timer | `Europe/Paris` |
| `TEST_DATABASE_URL` | base utilisée par les tests | fichier SQLite temporaire |
