"""Spike PostgreSQL : utilisateurs, workflows (définition en JSONB), événements déjà vus par les hooks.

Les 3 spikes de persistance (postgresql, mongodb, sqlite) exposent exactement la même
classe Store, pour que les tests et l'outil de mesure (../bench) soient identiques.
Pilote : psycopg 3 (le pilote PostgreSQL de référence en Python, utilisé aussi par SQLAlchemy).
"""
import os

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

DEFAULT_URL = "postgresql://area:area@localhost:55432/area_spike"

# Le schéma : 3 tables. Le couple (action_id, event_id) est la clé primaire de seen_events :
# c'est la base qui garantit qu'une même occurrence n'est gardée qu'une fois.
# JSONB : la définition du workflow est stockée en JSON binaire, interrogeable et indexable.
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS workflows (
    id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id    BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name       TEXT NOT NULL,
    definition JSONB NOT NULL,
    active     BOOLEAN NOT NULL DEFAULT TRUE
);
CREATE INDEX IF NOT EXISTS workflows_trigger_service
    ON workflows ((definition -> 'trigger' ->> 'service'));
CREATE TABLE IF NOT EXISTS seen_events (
    action_id TEXT NOT NULL,
    event_id  TEXT NOT NULL,
    seen_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (action_id, event_id)
);
"""


class Store:
    def __init__(self, url: str | None = None):
        self.url = url or os.getenv("DATABASE_URL", DEFAULT_URL)
        # autocommit=True : chaque requête est validée tout de suite,
        # les transactions sont ouvertes à la main (conn.transaction()) quand il en faut une.
        self.conn = psycopg.connect(self.url, autocommit=True, row_factory=dict_row)

    def close(self) -> None:
        self.conn.close()

    def init(self) -> None:
        self.conn.execute(SCHEMA)

    def reset(self) -> None:
        self.conn.execute("DROP TABLE IF EXISTS seen_events, workflows, users")
        self.init()

    # ---------- utilisateurs ----------
    def create_user(self, email: str, password_hash: str) -> int:
        # Requête paramétrée (%s) : l'email n'est jamais collé dans le texte SQL.
        row = self.conn.execute(
            "INSERT INTO users (email, password_hash) VALUES (%s, %s) RETURNING id", (email, password_hash)
        ).fetchone()
        return row["id"]

    def get_user(self, user_id: int) -> dict | None:
        return self.conn.execute("SELECT * FROM users WHERE id = %s", (user_id,)).fetchone()

    def get_user_by_email(self, email: str) -> dict | None:
        return self.conn.execute("SELECT * FROM users WHERE email = %s", (email,)).fetchone()

    def update_user_email(self, user_id: int, email: str) -> None:
        self.conn.execute("UPDATE users SET email = %s WHERE id = %s", (email, user_id))

    def delete_user(self, user_id: int) -> None:
        self.conn.execute("DELETE FROM users WHERE id = %s", (user_id,))

    # ---------- workflows ----------
    def create_workflow(self, user_id: int, name: str, definition: dict, active: bool = True) -> int:
        row = self.conn.execute(
            "INSERT INTO workflows (user_id, name, definition, active) VALUES (%s, %s, %s, %s) RETURNING id",
            (user_id, name, Jsonb(definition), active),
        ).fetchone()
        return row["id"]

    def get_workflow(self, workflow_id: int) -> dict | None:
        # psycopg relit le JSONB directement en dict Python.
        return self.conn.execute("SELECT * FROM workflows WHERE id = %s", (workflow_id,)).fetchone()

    def update_workflow(self, workflow_id: int, definition: dict | None = None, active: bool | None = None) -> None:
        if definition is not None:
            self.conn.execute("UPDATE workflows SET definition = %s WHERE id = %s", (Jsonb(definition), workflow_id))
        if active is not None:
            self.conn.execute("UPDATE workflows SET active = %s WHERE id = %s", (active, workflow_id))

    def count_workflows(self, user_id: int) -> int:
        return self.conn.execute("SELECT COUNT(*) AS n FROM workflows WHERE user_id = %s", (user_id,)).fetchone()["n"]

    def workflows_triggered_by(self, service: str) -> list[int]:
        # Ce que feront les hooks : « quels workflows actifs démarrent sur ce service ? »
        # La requête lit dans le JSONB (->, ->>) et profite de l'index défini dans le schéma.
        rows = self.conn.execute(
            "SELECT id FROM workflows WHERE active AND definition -> 'trigger' ->> 'service' = %s ORDER BY id",
            (service,),
        ).fetchall()
        return [r["id"] for r in rows]

    # ---------- hooks : déduplication ----------
    def record_event(self, action_id: str, event_id: str) -> bool:
        """Enregistre une occurrence. True si elle est nouvelle, False si elle était déjà vue."""
        row = self.conn.execute(
            "INSERT INTO seen_events (action_id, event_id) VALUES (%s, %s) ON CONFLICT DO NOTHING RETURNING 1",
            (action_id, event_id),
        ).fetchone()
        return row is not None

    def count_events(self) -> int:
        return self.conn.execute("SELECT COUNT(*) AS n FROM seen_events").fetchone()["n"]

    # ---------- transaction ----------
    def create_user_with_workflow(self, email: str, password_hash: str, name: str, definition: dict,
                                  fail_after_user: bool = False) -> int:
        """Crée un compte et son premier workflow ensemble : soit les deux, soit rien."""
        # Une exception dans le bloc annule toute la transaction (ROLLBACK automatique).
        with self.conn.transaction():
            user_id = self.create_user(email, password_hash)
            if fail_after_user:
                raise RuntimeError("panne simulée entre les deux écritures")
            self.create_workflow(user_id, name, definition)
        return user_id

    # ---------- migration ----------
    def migrate_add_timezone(self) -> None:
        """Ajoute un champ à une table qui contient déjà des données."""
        self.conn.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS timezone TEXT NOT NULL DEFAULT 'Europe/Paris'")
