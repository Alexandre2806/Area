#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

CONTAINER=area-pg
DB_PORT=55433
MAIL_CONTAINER=area-mailpit
SMTP_PORT=1025
MAIL_UI_PORT=8025
PORT="${PORT:-8081}"
PID_FILE=.server.pid
LOG_FILE=server.log
SECRET_FILE=.jwt_secret
TOKEN_KEY_FILE=.token_key

server_running() {
    [ -f "$PID_FILE" ] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null
}

stop() {
    if server_running; then
        kill "$(cat "$PID_FILE")"
    fi
    rm -f "$PID_FILE"
    docker stop "$CONTAINER" "$MAIL_CONTAINER" >/dev/null 2>&1 || true
    echo "Serveur, base et Mailpit arrêtés."
}

start_database() {
    if docker ps -a --format '{{.Names}}' | grep -qx "$CONTAINER"; then
        docker start "$CONTAINER" >/dev/null
    else
        docker run -d --name "$CONTAINER" -e POSTGRES_USER=area -e POSTGRES_PASSWORD=area -e POSTGRES_DB=area \
            -p "$DB_PORT:5432" postgres:17-alpine >/dev/null
    fi
    until docker exec "$CONTAINER" pg_isready -U area -q; do
        sleep 1
    done
}

start_mailpit() {
    if docker ps -a --format '{{.Names}}' | grep -qx "$MAIL_CONTAINER"; then
        docker start "$MAIL_CONTAINER" >/dev/null
    else
        docker run -d --name "$MAIL_CONTAINER" -p "$SMTP_PORT:1025" -p "$MAIL_UI_PORT:8025" axllent/mailpit >/dev/null
    fi
}

start() {
    if server_running; then
        echo "Le serveur tourne déjà. Pour l'arrêter : ./launch.sh stop"
        exit 1
    fi

    if [ ! -d .venv ]; then
        python3 -m venv .venv
    fi
    .venv/bin/pip install -q -r requirements-dev.txt

    start_database
    start_mailpit

    if [ -f ../.env ]; then
        set -a
        . ../.env
        set +a
    fi

    if [ ! -f "$SECRET_FILE" ]; then
        .venv/bin/python -c "import secrets; print(secrets.token_urlsafe(32))" > "$SECRET_FILE"
    fi
    export JWT_SECRET="$(cat "$SECRET_FILE")"
    if [ -z "$TOKEN_ENCRYPTION_KEY" ]; then
        if [ ! -f "$TOKEN_KEY_FILE" ]; then
            .venv/bin/python -c "import base64, os; print(base64.urlsafe_b64encode(os.urandom(32)).decode())" > "$TOKEN_KEY_FILE"
        fi
        export TOKEN_ENCRYPTION_KEY="$(cat "$TOKEN_KEY_FILE")"
    fi
    export DATABASE_URL="postgresql+psycopg://area:area@localhost:$DB_PORT/area"
    export PORT
    export PUBLIC_URL="http://localhost:$PORT"
    export SMTP_HOST=localhost
    export SMTP_PORT

    .venv/bin/alembic upgrade head
    .venv/bin/python -m app.db.seed

    nohup .venv/bin/python -m app.main > "$LOG_FILE" 2>&1 &
    echo $! > "$PID_FILE"
    sleep 2
    if ! server_running; then
        echo "Le serveur n'a pas démarré :"
        tail -n 20 "$LOG_FILE"
        rm -f "$PID_FILE"
        exit 1
    fi
    echo "Serveur lancé : http://localhost:$PORT/docs (logs : server/$LOG_FILE)"
    echo "Mails envoyés : http://localhost:$MAIL_UI_PORT"
    echo "Pour l'arrêter : ./launch.sh stop"
}

if [ "${1:-}" = "stop" ]; then
    stop
else
    start
fi
