"""Les 8 étapes du spike, identiques pour les 3 bases (seule la fixture `store` change)."""
import threading

import pytest

from store import Store

WORKFLOW = {
    "trigger": {"service": "timer", "action": "every_day", "params": {"time": "09:00"}},
    "condition": None,
    "reactions": [{"service": "discord", "action": "send_message", "params": {"text": "{{ trigger.time }}"}}],
}


# Chaque test part d'une base vide : les collections sont supprimées puis recréées.
# Le serveur doit tourner (voir ../docker-compose.yml) ; adresse lue dans DATABASE_URL.
@pytest.fixture
def store():
    s = Store()
    s.reset()
    yield s
    s.close()


@pytest.fixture
def new_store(store):
    """Fabrique d'autres connexions vers la même base, une par thread."""
    opened = []

    def make():
        s = Store(store.url)
        opened.append(s)
        return s

    yield make
    for s in opened:
        s.close()


# 1. Créer, relire et modifier un utilisateur.
def test_user_crud(store):
    user_id = store.create_user("yohan@example.com", "hash")
    assert store.get_user(user_id)["email"] == "yohan@example.com"
    store.update_user_email(user_id, "yohan@epitech.eu")
    assert store.get_user_by_email("yohan@epitech.eu")["id"] == user_id


# 2. Créer, relire et modifier un workflow : la définition JSON revient à l'identique.
def test_workflow_crud(store):
    user_id = store.create_user("a@example.com", "hash")
    wf_id = store.create_workflow(user_id, "rappel", WORKFLOW)
    assert store.get_workflow(wf_id)["definition"] == WORKFLOW
    changed = {**WORKFLOW, "reactions": WORKFLOW["reactions"] * 4}
    store.update_workflow(wf_id, definition=changed, active=False)
    wf = store.get_workflow(wf_id)
    assert len(wf["definition"]["reactions"]) == 4
    assert wf["active"] is False


# 3. Chercher dans le JSON : les workflows actifs qui démarrent sur « timer ».
def test_query_inside_workflow_definition(store):
    user_id = store.create_user("a@example.com", "hash")
    timer = store.create_workflow(user_id, "timer", WORKFLOW)
    github = {**WORKFLOW, "trigger": {"service": "github", "action": "new_issue", "params": {}}}
    store.create_workflow(user_id, "github", github)
    store.create_workflow(user_id, "inactif", WORKFLOW, active=False)
    assert store.workflows_triggered_by("timer") == [timer]


# 4. Le même événement inséré deux fois n'est gardé qu'une fois.
def test_same_event_twice_is_kept_once(store):
    assert store.record_event("github:new_issue:42", "issue-1001") is True
    assert store.record_event("github:new_issue:42", "issue-1001") is False
    assert store.count_events() == 1


# 5. Même chose quand 8 hooks reçoivent le même événement exactement en même temps.
def test_same_event_in_parallel_is_kept_once(store, new_store):
    results, errors = [], []
    barrier = threading.Barrier(8)

    # Chaque thread ouvre sa propre connexion, comme 8 hooks séparés.
    def worker():
        s = new_store()
        barrier.wait()
        try:
            results.append(s.record_event("gmail:new_mail:7", "msg-abc"))
        except Exception as exc:
            errors.append(exc)

    threads = [threading.Thread(target=worker) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []
    assert results.count(True) == 1
    assert store.count_events() == 1


# 6. Transaction : si la 2e écriture échoue, la 1re est annulée (pas de compte sans workflow).
def test_transaction_rolls_back(store):
    with pytest.raises(RuntimeError):
        store.create_user_with_workflow("b@example.com", "hash", "wf", WORKFLOW, fail_after_user=True)
    assert store.get_user_by_email("b@example.com") is None
    user_id = store.create_user_with_workflow("c@example.com", "hash", "wf", WORKFLOW)
    assert store.count_workflows(user_id) == 1


# 7. Migration : ajouter un champ sans perdre les données existantes ; la relancer ne casse rien.
def test_migration_keeps_existing_data(store):
    user_id = store.create_user("d@example.com", "hash")
    store.migrate_add_timezone()
    store.migrate_add_timezone()
    user = store.get_user(user_id)
    assert user["email"] == "d@example.com"
    assert user["timezone"] == "Europe/Paris"


# 8a. Sécurité : un opérateur MongoDB glissé à la place d'un email ({"$ne": ""} correspondrait
# à n'importe quel compte) est refusé ; il faut ce contrôle à la main dans le code.
def test_injection_is_treated_as_data(store):
    store.create_user("e@example.com", "hash")
    assert store.get_user_by_email("' OR '1'='1") is None
    with pytest.raises(TypeError):
        store.get_user_by_email({"$ne": ""})


# 8b. Sécurité : supprimer un compte supprime ses workflows (pas de clé étrangère : écrit à la main).
def test_deleting_user_deletes_its_workflows(store):
    user_id = store.create_user("f@example.com", "hash")
    store.create_workflow(user_id, "wf", WORKFLOW)
    store.delete_user(user_id)
    assert store.count_workflows(user_id) == 0


# Comparaison avec SQLite : pendant qu'une transaction d'écriture est ouverte (ex. un run de
# workflow qui écrit son historique), un hook écrit un autre événement sans attendre
# (verrous par document).
def test_open_write_transaction_does_not_block_other_writers(store, new_store):
    hook = new_store()
    with store.client.start_session() as session:
        with session.start_transaction():
            store.db.seen_events.insert_one({"action_id": "run", "event_id": "history"}, session=session)
            assert hook.record_event("timer", "tick-1") is True
