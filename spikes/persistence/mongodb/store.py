"""Spike MongoDB : utilisateurs, workflows (documents), événements déjà vus par les hooks.

Les 3 spikes de persistance (postgresql, mongodb, sqlite) exposent exactement la même
classe Store, pour que les tests et l'outil de mesure (../bench) soient identiques.
Pilote : pymongo (le pilote officiel). Les identifiants sont des ObjectId, renvoyés en texte.
"""
import os

from bson import ObjectId
from pymongo import ASCENDING, MongoClient
from pymongo.errors import DuplicateKeyError

# directConnection + replicaSet : les transactions MongoDB n'existent que sur un replica set,
# même avec un seul serveur. Voir ../docker-compose.yml.
DEFAULT_URL = "mongodb://localhost:57017/area_spike?replicaSet=rs0&directConnection=true"


def _check_text(value) -> str:
    # Sans ce contrôle, un JSON reçu par l'API comme {"$ne": ""} serait pris pour un opérateur
    # MongoDB et ferait correspondre n'importe quel document (injection NoSQL).
    if not isinstance(value, str):
        raise TypeError("une chaîne de caractères est attendue")
    return value


def _out(doc: dict | None) -> dict | None:
    if doc is None:
        return None
    doc["id"] = str(doc.pop("_id"))
    if "user_id" in doc:
        doc["user_id"] = str(doc["user_id"])
    return doc


class Store:
    def __init__(self, url: str | None = None):
        self.url = url or os.getenv("DATABASE_URL", DEFAULT_URL)
        self.client = MongoClient(self.url, serverSelectionTimeoutMS=5000)
        self.db = self.client.get_default_database("area_spike")

    def close(self) -> None:
        self.client.close()

    def init(self) -> None:
        # Pas de schéma imposé : seuls les index sont créés. Ce sont eux qui portent
        # l'unicité de l'email et la déduplication des événements.
        self.db.users.create_index("email", unique=True)
        self.db.workflows.create_index([("definition.trigger.service", ASCENDING)])
        self.db.workflows.create_index("user_id")
        self.db.seen_events.create_index([("action_id", ASCENDING), ("event_id", ASCENDING)], unique=True)

    def reset(self) -> None:
        for name in ("users", "workflows", "seen_events"):
            self.db.drop_collection(name)
        # Une collection utilisée dans une transaction doit exister avant la transaction.
        for name in ("users", "workflows", "seen_events"):
            self.db.create_collection(name)
        self.init()

    # ---------- utilisateurs ----------
    def create_user(self, email: str, password_hash: str, session=None) -> str:
        res = self.db.users.insert_one({"email": _check_text(email), "password_hash": password_hash}, session=session)
        return str(res.inserted_id)

    def get_user(self, user_id: str) -> dict | None:
        return _out(self.db.users.find_one({"_id": ObjectId(user_id)}))

    def get_user_by_email(self, email: str) -> dict | None:
        return _out(self.db.users.find_one({"email": _check_text(email)}))

    def update_user_email(self, user_id: str, email: str) -> None:
        self.db.users.update_one({"_id": ObjectId(user_id)}, {"$set": {"email": _check_text(email)}})

    def delete_user(self, user_id: str) -> None:
        # Pas de clé étrangère : la suppression en cascade s'écrit à la main,
        # dans une transaction pour ne jamais laisser de workflows orphelins.
        with self.client.start_session() as session:
            session.with_transaction(lambda s: (
                self.db.workflows.delete_many({"user_id": ObjectId(user_id)}, session=s),
                self.db.users.delete_one({"_id": ObjectId(user_id)}, session=s),
            ))

    # ---------- workflows ----------
    def create_workflow(self, user_id: str, name: str, definition: dict, active: bool = True, session=None) -> str:
        doc = {"user_id": ObjectId(user_id), "name": name, "definition": definition, "active": active}
        return str(self.db.workflows.insert_one(doc, session=session).inserted_id)

    def get_workflow(self, workflow_id: str) -> dict | None:
        return _out(self.db.workflows.find_one({"_id": ObjectId(workflow_id)}))

    def update_workflow(self, workflow_id: str, definition: dict | None = None, active: bool | None = None) -> None:
        changes = {}
        if definition is not None:
            changes["definition"] = definition
        if active is not None:
            changes["active"] = active
        if changes:
            self.db.workflows.update_one({"_id": ObjectId(workflow_id)}, {"$set": changes})

    def count_workflows(self, user_id: str) -> int:
        return self.db.workflows.count_documents({"user_id": ObjectId(user_id)})

    def workflows_triggered_by(self, service: str) -> list[str]:
        # Ce que feront les hooks : « quels workflows actifs démarrent sur ce service ? »
        cursor = self.db.workflows.find(
            {"active": True, "definition.trigger.service": _check_text(service)}, {"_id": 1}
        ).sort("_id", ASCENDING)
        return [str(d["_id"]) for d in cursor]

    # ---------- hooks : déduplication ----------
    def record_event(self, action_id: str, event_id: str) -> bool:
        """Enregistre une occurrence. True si elle est nouvelle, False si elle était déjà vue."""
        try:
            self.db.seen_events.insert_one({"action_id": _check_text(action_id), "event_id": _check_text(event_id)})
            return True
        except DuplicateKeyError:
            return False

    def count_events(self) -> int:
        return self.db.seen_events.count_documents({})

    # ---------- transaction ----------
    def create_user_with_workflow(self, email: str, password_hash: str, name: str, definition: dict,
                                  fail_after_user: bool = False) -> str:
        """Crée un compte et son premier workflow ensemble : soit les deux, soit rien."""
        def body(session):
            user_id = self.create_user(email, password_hash, session=session)
            if fail_after_user:
                raise RuntimeError("panne simulée entre les deux écritures")
            self.create_workflow(user_id, name, definition, session=session)
            return user_id

        with self.client.start_session() as session:
            return session.with_transaction(body)

    # ---------- migration ----------
    def migrate_add_timezone(self) -> None:
        """Ajoute un champ aux documents existants (MongoDB n'a pas d'outil de migration intégré)."""
        self.db.users.update_many({"timezone": {"$exists": False}}, {"$set": {"timezone": "Europe/Paris"}})
