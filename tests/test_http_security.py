"""Transport, authentication, and input validation contracts of the local API."""
import re
import secrets
import sqlite3

from fastapi.testclient import TestClient
import pytest

from backend.http_security import MAX_API_BODY, MAX_RECORD_ID
from backend.main import create_app


@pytest.fixture
def local(tmp_path):
    path = tmp_path / "campus.sqlite3"
    with TestClient(create_app(path), base_url="http://127.0.0.1") as client:
        yield client, path


def credentials():
    return {"username": "audit-admin", "password": secrets.token_urlsafe(24)}


def test_all_private_api_operations_require_authentication(local):
    client, _ = local
    paths = client.get("/openapi.json").json()["paths"]
    public = {"/api/status", "/api/login", "/api/setup", "/api/logout"}
    for template, operations in paths.items():
        if template in public:
            continue
        path = re.sub(r"\{[^}]+\}", "1", template)
        for method in operations:
            response = client.request(method, path)
            assert response.status_code == 401, (method, path, response.text)
            assert response.headers["cache-control"] == "no-store"


def test_all_web_pages_use_local_scripts_and_cannot_be_framed(local):
    client, _ = local
    for url in ("/", "/docs", "/redoc"):
        response = client.get(url)
        assert response.is_success
        assert "script-src 'self'" in response.headers["content-security-policy"]
        assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
        assert response.headers["x-frame-options"] == "DENY"
        assert 'src="https://' not in response.text and 'src="//' not in response.text
    assert "/api/assurance/evaluate" in client.get("/docs").text


def test_host_and_origin_rejections_do_not_claim_admin(local):
    client, _ = local
    setup = credentials()
    assert client.get("/api/status", headers={"host": "untrusted.invalid"}).status_code == 400
    for metadata in ({"origin": "null"}, {"origin": "http://127.0.0.1:81"},
                     {"sec-fetch-site": "same-site"}, {"sec-fetch-site": "cross-site"}):
        response = client.post("/api/setup", json=setup, headers=metadata)
        assert response.status_code == 403
        assert response.headers["cache-control"] == "no-store"
    assert client.get("/api/status").json()["setup_required"]
    response = client.post("/api/setup", json=setup, headers={"origin": "http://127.0.0.1",
                                                               "sec-fetch-site": "same-origin"})
    assert response.status_code == 201


def test_body_limit_with_known_and_streamed_lengths(local):
    client, _ = local
    for body in (b" " * (MAX_API_BODY + 1), iter([b" " * MAX_API_BODY, b" "])):
        response = client.post("/api/setup", content=body, headers={"Content-Type": "application/json"})
        assert response.status_code == 413
        assert response.headers["cache-control"] == "no-store"
    assert client.post("/api/setup", json=credentials()).status_code == 201


def test_validation_messages_keep_submitted_keys_and_values_private(local):
    client, _ = local
    private_name = secrets.token_urlsafe(12)
    private_value = secrets.token_urlsafe(20)
    response = client.post("/api/setup", json={**credentials(), private_name: private_value})
    assert response.status_code == 422
    assert private_name not in response.text and private_value not in response.text
    assert client.post("/api/setup", json=credentials()).status_code == 201
    response = client.post("/api/assurance/flows", json={
        "service_id": "exam", "source": "authorized_flow_summary", "observed_at": "2020-01-01T12:00:00Z",
        "features": {private_name: private_value, "b": 1.0, "c": 1.0, "d": 1.0},
    })
    assert response.status_code == 422
    assert private_name not in response.text and private_value not in response.text


def test_unsupported_record_ids_are_validation_errors(local):
    client, _ = local
    assert client.post("/api/setup", json=credentials()).status_code == 201
    unsupported = MAX_RECORD_ID + 1
    assert client.get(f"/api/incidents/{unsupported}/history").status_code == 422
    assert client.get(f"/api/assurance/study-jobs/{unsupported}").status_code == 422
    assert client.get("/api/recovery/history", params={"incident_id": unsupported}).status_code == 422
    assert client.post("/api/assurance/evaluate", json={"observation_id": unsupported}).status_code == 422
    assert client.post("/api/same-net/audit", json={"observation_id": unsupported}).status_code == 422


def test_session_expiry_revocation_and_throttle(local):
    client, path = local
    account = credentials()
    assert client.post("/api/setup", json=account).status_code == 201
    original = client.cookies.get("netsaviour_session")
    assert client.post("/api/logout").is_success
    assert client.get("/api/dashboard", headers={"cookie": f"netsaviour_session={original}"}).status_code == 401
    assert client.post("/api/login", json=account).is_success
    assert client.cookies.get("netsaviour_session") != original
    with sqlite3.connect(path) as db:
        db.execute("UPDATE sessions SET expires_at=0")
    assert client.get("/api/dashboard").status_code == 401
    for _ in range(10):
        assert client.post("/api/login", json=dict(account, password="incorrect")).status_code == 401
    assert client.post("/api/login", json=account).status_code == 429
