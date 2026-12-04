from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_ping_answers_ok():
    response = client.get("/ping")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_openapi_description_is_served():
    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert "/ping" in response.json()["paths"]


def test_swagger_page_is_served():
    response = client.get("/docs")
    assert response.status_code == 200
