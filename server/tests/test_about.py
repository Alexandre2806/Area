import time

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_about_json_follows_the_subject_format():
    body = client.get("/about.json").json()
    assert body["client"]["host"] == "testclient"
    assert abs(body["server"]["current_time"] - time.time()) < 5
    for service in body["server"]["services"]:
        assert "name" in service
        assert "description" in service
        assert "actions" in service
        assert "reactions" in service


def test_about_json_is_in_openapi():
    assert "/about.json" in client.get("/openapi.json").json()["paths"]


def test_about_json_says_which_account_each_service_needs():
    services = {service["name"]: service for service in client.get("/about.json").json()["server"]["services"]}
    assert services["gmail"]["oauth"] == "google"
    assert services["discord"]["oauth"] == "discord"
    assert services["timer"]["oauth"] is None
