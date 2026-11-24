"""End-to-end API tests using a separate SQLite database per test."""
from datetime import datetime, timedelta, timezone
import secrets
import sqlite3

from fastapi.testclient import TestClient
import pytest

from backend.main import create_app


@pytest.fixture
def access(tmp_path):
    path = tmp_path / "campus.sqlite3"
    credentials = {"username": "tester", "password": secrets.token_urlsafe(18)}
    with TestClient(create_app(path), base_url="http://127.0.0.1") as client:
        assert client.get("/api/status").json() == {"authenticated": False, "setup_required": True}
        assert client.get("/api/dashboard").status_code == 401
        assert client.post("/api/setup", json=credentials).status_code == 201
        yield client, credentials, path


def schedule(client, **changes):
    now = datetime.now(timezone.utc)
    event = {"name": "Online examination", "start_at": (now - timedelta(hours=1)).isoformat(),
             "end_at": (now + timedelta(hours=1)).isoformat(), "expected_devices": 150,
             "expected_behavior": "elevated", "critical_service": "exam", "priority": 1}
    return client.post("/api/events", json=event | changes)


def sample(client, scenario):
    response = client.post("/api/simulate", json={"scenario": scenario})
    assert response.status_code == 201, response.text
    return response.json()


def test_auth_and_validation(access):
    client, credentials, path = access
    assert client.post("/api/setup", json=credentials).status_code == 409
    assert client.post("/api/simulate", json={"scenario": "normal"},
                       headers={"origin": "https://example.invalid"}).status_code == 403
    assert client.post("/api/logout").status_code == 200
    assert client.get("/api/status").json() == {"authenticated": False, "setup_required": False}
    assert client.post("/api/login", json=credentials | {"password": "incorrect"}).status_code == 401
    response = client.post("/api/login", json=credentials)
    assert response.status_code == 200
    assert "HttpOnly" in response.headers["set-cookie"]
    assert "SameSite=strict" in response.headers["set-cookie"]
    with sqlite3.connect(path) as db:
        assert credentials["password"] not in db.execute("SELECT password_hash FROM users").fetchone()[0]
        assert client.cookies.get("netsaviour_session") != db.execute("SELECT token_hash FROM sessions").fetchone()[0]
    assert schedule(client, start_at="2026-01-01T09:00:00").status_code == 422
    assert schedule(client, critical_service="unknown").status_code == 422


def test_scope_and_security_independence(access):
    client, _, _ = access
    assert client.get("/api/dashboard").json()["observations"] == []
    assert sample(client, "normal")["assessment"]["classification"] == "ordinary"
    assert schedule(client, critical_service="records").status_code == 201
    assert schedule(client, expected_devices=9).status_code == 201
    assert schedule(client, expected_behavior="normal").status_code == 201
    assert schedule(client, start_at="2000-01-01T00:00:00Z", end_at="2000-01-02T00:00:00Z").status_code == 201
    before = sample(client, "exam_load")
    assert before["event_names"] == []
    assert before["assessment"]["classification"] == "unexplained_load"
    assert schedule(client).status_code == 201
    busy = sample(client, "exam_load")
    assert busy["event_names"] == ["Online examination"]
    assert busy["assessment"]["classification"] == "expected_load"
    assert busy["assessment"]["baseline_b"] == "unexplained_load"
    risk = sample(client, "exam_suspicious")
    assert risk["event_names"] == ["Online examination"]
    assert risk["prediction"]["label"] == "suspicious"
    assert risk["assessment"]["classification"] == "security_review"
    invalid = client.post("/api/predict", json={"features": {"flows_per_sec": 12}}).json()
    assert invalid["label"] == "unknown" and invalid["probability"] is None
    assert client.get("/api/dashboard").json()["observation_total"] == 4
    older = client.get("/api/observations", params={"before_id": risk["id"], "limit": 1}).json()
    assert older["observations"][0]["id"] == busy["id"]


def test_fault_twin_and_persistence(access):
    client, _, path = access
    failed = sample(client, "link_failure")
    assert failed["source"] == "simulated" and failed["latency_ms"] is None
    assert failed["assessment"]["classification"] == "network_fault"
    preview = client.post("/api/twin/preview", json={"observation_id": failed["id"], "action": "backup_path"}).json()
    assert preview["status"] == "preview" and preview["feasible"]
    assert preview["before"]["exam"] == "offline" and preview["after"]["exam"] == "available"
    command = f"/api/twin/{preview['id']}/approve"
    approved = client.post(command).json()
    assert approved["status"] == "approved" and approved["approved_at"]
    assert any(link["id"] == "backup" and link["status"] == "up" for link in approved["applied_topology"]["links"])
    assert client.post(command).json()["approved_at"] == approved["approved_at"]
    live = client.get("/api/dashboard").json()
    assert next(s for s in live["services"] if s["id"] == "exam")["status"] == "offline"
    failed_server = sample(client, "server_down")
    bad = client.post("/api/twin/preview", json={"observation_id": failed_server["id"], "action": "backup_path"}).json()
    assert not bad["feasible"]
    assert client.post(f"/api/twin/{bad['id']}/approve").status_code == 409
    value = client.patch("/api/services/records", json={"priority": 1})
    assert value.status_code == 200
    with TestClient(create_app(path), base_url="http://127.0.0.1") as reopened:
        reopened.cookies.update(client.cookies)
        dashboard = reopened.get("/api/dashboard").json()
        assert dashboard["observation_total"] == 2
        assert len(dashboard["experiments"]) == 2


def test_incident_memory_and_admin_history(access):
    client, _, _ = access
    sample(client, "link_failure")
    first = client.get("/api/dashboard").json()["incidents"][0]
    url = f"/api/incidents/{first['id']}/review"
    assert client.post(url, json={"status": "resolved", "action": "Checked path", "result": ""}).status_code == 422
    assert client.post(url, json={"status": "investigating", "action": "Checked primary link"}).status_code == 200
    assert client.post(url, json={"status": "resolved", "action": "Tested backup",
                                  "result": "Simulation restored the portal"}).status_code == 200
    sample(client, "link_failure")
    second = client.get("/api/dashboard").json()["incidents"][0]
    matches = client.get(f"/api/incidents/{second['id']}/similar").json()["cases"]
    assert matches[0]["id"] == first["id"] and matches[0]["score"] == 1
    assert matches[0]["reasons"] and matches[0]["status"] == "resolved"
    history = client.get(f"/api/incidents/{first['id']}/history").json()
    assert [a["status"] for a in history["actions"]] == ["investigating", "resolved"]


@pytest.mark.parametrize("scenario,expected", [("congestion", "degraded"), ("ambiguous", "degraded"),
                                               ("device_offline", "network_fault"), ("server_down", "network_fault")])
def test_health_scenarios(access, scenario, expected):
    client, _, _ = access
    record = sample(client, scenario)
    assert record["assessment"]["classification"] == expected
    assert record["assessment"]["symptoms"] and record["assessment"]["actions"]
