from fastapi.testclient import TestClient

from main import app, get_provider

# Client de test : envoie des requêtes à l'application sans lancer de vrai serveur.
client = TestClient(app)


# /ping répond 200 et {"status": "ok"}.
def test_ping():
    response = client.get("/ping")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# Un workflow complet (1 déclencheur, 1 réaction) est accepté avec 201.
def test_valid_workflow():
    body = {"name": "demo", "trigger": {"service": "timer", "action": "every_day"},
            "reactions": [{"service": "discord", "action": "send_message"}]}
    assert client.post("/workflows", json=body).status_code == 201


# Un workflow sans réaction est refusé : 400 et l'erreur « invalid_workflow ».
def test_workflow_without_reaction_is_rejected():
    body = {"name": "demo", "trigger": {"service": "timer", "action": "every_day"}, "reactions": []}
    response = client.post("/workflows", json=body)
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_workflow"


# La description OpenAPI est servie et contient bien la route /ping.
def test_openapi_is_served():
    assert "/ping" in client.get("/openapi.json").json()["paths"]


# Avec le faux modèle, le résumé est toujours le même : les 12 premiers mots + « … ».
def test_summarize_with_deterministic_provider():
    text = "un deux trois quatre cinq six sept huit neuf dix onze douze treize"
    response = client.post("/summarize", json={"text": text})
    assert response.status_code == 200
    assert response.json() == {"summary": "un deux trois quatre cinq six sept huit neuf dix onze douze…",
                               "provider": "fake"}


# Un texte vide est refusé : 400 et l'erreur « invalid_request ».
def test_summarize_rejects_empty_text():
    response = client.post("/summarize", json={"text": ""})
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_request"


# Si le modèle plante, /summarize répond 502 « llm_unavailable » au lieu de planter.
# On remplace le fournisseur par « Broken », qui lève toujours une erreur, puis on
# remet tout comme avant (dependency_overrides.clear) pour ne pas gêner les autres tests.
def test_summarize_returns_502_when_model_fails():
    class Broken:
        name = "broken"

        def summarize(self, text: str) -> str:
            raise TimeoutError

    app.dependency_overrides[get_provider] = lambda: Broken()
    try:
        response = client.post("/summarize", json={"text": "bonjour"})
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 502
    assert response.json() == {"error": "llm_unavailable"}
