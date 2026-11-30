"""Spike SQLite : utilisateurs, workflows (définition en JSON), événements déjà vus par les hooks.

Les 3 spikes de persistance (postgresql, mongodb, sqlite) exposent exactement la même
classe Store, pour que les tests et l'outil de mesure (../bench) soient identiques.
SQLite est dans la bibliothèque standard de Python : aucune dépendance, la base est un fichier.
"""
import json
import os
import sqlite3

# Le schéma : 3 tables. Le couple (action_id, event_id) est la clé primaire de seen_events :
# c'est la base qui garantit qu'une même occurrence n'est gardée qu'une fois.
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS workflows (
    id         INTEGER PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name       TEXT NOT NULL,
    definition TEXT NOT NULL CHECK (json_valid(definition)),
    active     INTEGER NOT NULL DEFAULT 1
);
CREATE INDEX IF NOT EXISTS workflows_trigger_service
    ON workflows (json_extract(definition, '$.trigger.service'));
CREATE TABLE IF NOT EXISTS seen_events (
    action_id TEXT NOT NULL,
    event_id  TEXT NOT NULL,
    seen_at   TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (action_id, event_id)
);
"""


class Store:
    def __init__(self, url: str | None = None):
        # Pour SQLite, « l'URL » est le chemin du fichier (lu dans DATABASE_URL).
        self.url = url or os.getenv("DATABASE_URL", "spike.db")
        # check_same_thread=False : chaque thread garde sa propre connexion, mais les tests
        # doivent pouvoir les fermer depuis le thread principal.
        # isolation_level=None : chaque requête est validée tout de suite,
        # les transactions sont ouvertes à la main (BEGIN … COMMIT) quand il en faut une.
        self.conn = sqlite3.connect(self.url, isolation_level=None, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        # Les clés étrangères (ON DELETE CASCADE) sont désactivées par défaut dans SQLite :
        # il faut les activer à chaque connexion, sinon elles sont ignorées sans erreur.
        self.conn.execute("PRAGMA foreign_keys = ON")

    def close(self) -> None:
        self.conn.close()

    def init(self) -> None:
        self.conn.executescript(SCHEMA)

    def reset(self) -> None:
        self.conn.executescript("DROP TABLE IF EXISTS seen_events; DROP TABLE IF EXISTS workflows; DROP TABLE IF EXISTS users;")
        self.init()

    # ---------- utilisateurs ----------
    def create_user(self, email: str, password_hash: str) -> int:
        # Requête paramétrée (?) : l'email n'est jamais collé dans le texte SQL.
        cur = self.conn.execute("INSERT INTO users (email, password_hash) VALUES (?, ?)", (email, password_hash))
        return cur.lastrowid

    def get_user(self, user_id: int) -> dict | None:
        row = self.conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return dict(row) if row else None

    def get_user_by_email(self, email: str) -> dict | None:
        row = self.conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        return dict(row) if row else None

    def update_user_email(self, user_id: int, email: str) -> None:
        self.conn.execute("UPDATE users SET email = ? WHERE id = ?", (email, user_id))

    def delete_user(self, user_id: int) -> None:
        self.conn.execute("DELETE FROM users WHERE id = ?", (user_id,))

    # ---------- workflows ----------
    def create_workflow(self, user_id: int, name: str, definition: dict, active: bool = True) -> int:
        cur = self.conn.execute(
            "INSERT INTO workflows (user_id, name, definition, active) VALUES (?, ?, ?, ?)",
            (user_id, name, json.dumps(definition), int(active)),
        )
        return cur.lastrowid

    def get_workflow(self, workflow_id: int) -> dict | None:
        row = self.conn.execute("SELECT * FROM workflows WHERE id = ?", (workflow_id,)).fetchone()
        if not row:
            return None
        wf = dict(row)
        wf["definition"] = json.loads(wf["definition"])
        wf["active"] = bool(wf["active"])
        return wf

    def update_workflow(self, workflow_id: int, definition: dict | None = None, active: bool | None = None) -> None:
        if definition is not None:
            self.conn.execute("UPDATE workflows SET definition = ? WHERE id = ?", (json.dumps(definition), workflow_id))
        if active is not None:
            self.conn.execute("UPDATE workflows SET active = ? WHERE id = ?", (int(active), workflow_id))

    def count_workflows(self, user_id: int) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM workflows WHERE user_id = ?", (user_id,)).fetchone()[0]

    def workflows_triggered_by(self, service: str) -> list[int]:
        # Ce que feront les hooks : « quels workflows actifs démarrent sur ce service ? »
        # La requête lit dans le JSON de la définition (json_extract).
        rows = self.conn.execute(
            "SELECT id FROM workflows WHERE active = 1 AND json_extract(definition, '$.trigger.service') = ? ORDER BY id",
            (service,),
        ).fetchall()
        return [r[0] for r in rows]

    # ---------- hooks : déduplication ----------
    def record_event(self, action_id: str, event_id: str) -> bool:
        """Enregistre une occurrence. True si elle est nouvelle, False si elle était déjà vue."""
        cur = self.conn.execute(
            "INSERT OR IGNORE INTO seen_events (action_id, event_id) VALUES (?, ?)", (action_id, event_id)
        )
        return cur.rowcount == 1

    def count_events(self) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM seen_events").fetchone()[0]

    # ---------- transaction ----------
    def create_user_with_workflow(self, email: str, password_hash: str, name: str, definition: dict,
                                  fail_after_user: bool = False) -> int:
        """Crée un compte et son premier workflow ensemble : soit les deux, soit rien."""
        self.conn.execute("BEGIN")
        try:
            user_id = self.create_user(email, password_hash)
            if fail_after_user:
                raise RuntimeError("panne simulée entre les deux écritures")
            self.create_workflow(user_id, name, definition)
            self.conn.execute("COMMIT")
            return user_id
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    # ---------- migration ----------
    def migrate_add_timezone(self) -> None:
        """Ajoute un champ à une table qui contient déjà des données."""
        columns = [r[1] for r in self.conn.execute("PRAGMA table_info(users)")]
        if "timezone" not in columns:
            self.conn.execute("ALTER TABLE users ADD COLUMN timezone TEXT NOT NULL DEFAULT 'Europe/Paris'")
