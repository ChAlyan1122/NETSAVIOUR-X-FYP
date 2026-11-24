"""Exercise the built local app over HTTP and retain an incident across a real restart."""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import sys
import time

import httpx

ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def live_server(db, port):
    env = {**os.environ, "NETSAVIOUR_DB_PATH": str(db), "NETSAVIOUR_SECURE_COOKIE": "0"}
    proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "backend.main:app",
                             "--host", "127.0.0.1", "--port", str(port)], cwd=ROOT,
                            env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}"
    try:
        with httpx.Client(base_url=base, trust_env=False, timeout=2.0) as probe:
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    raise RuntimeError("The local test server exited during startup.")
                try:
                    if probe.get("/api/status").is_success:
                        break
                except httpx.TransportError:
                    pass
                time.sleep(0.15)
            else:
                raise TimeoutError("The local test server did not become ready.")
        yield base
    finally:
        proc.terminate()
        proc.wait(timeout=10)


def test_packaged_assets_context_and_restart(tmp_path):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    db = tmp_path / "restart.sqlite3"
    with live_server(db, port) as base, httpx.Client(base_url=base, trust_env=False) as client:
        home = client.get("/")
        assert home.status_code == 200 and "NETSAVIOUR" in home.text.upper()
        scripts = re.findall(r'<script[^>]+src="([^"]+)"', home.text)
        assert scripts and all(client.get(src).status_code == 200 for src in scripts)
        assert client.get("/api/dashboard").status_code == 401
        credentials = {"username": "workflow-test", "password": secrets.token_urlsafe(24)}
        assert client.post("/api/setup", json=credentials).status_code == 201
        def sample(scenario):
            response = client.post("/api/simulate", json={"scenario": scenario})
            response.raise_for_status()
            return response.json()["assessment"]
        assert sample("exam_load")["proposed_c"] == "unexplained_load"
        now = datetime.now(timezone.utc)
        event = {"name": "Semester exam", "expected_devices": 150, "expected_behavior": "elevated",
                 "priority": 1, "critical_service": "exam", "start_at": (now-timedelta(minutes=5)).isoformat(),
                 "end_at": (now+timedelta(minutes=30)).isoformat()}
        assert client.post("/api/events", json=event).status_code == 201
        load = sample("exam_load")
        assert (load["baseline_b"], load["proposed_c"]) == ("unexplained_load", "expected_load")
        assert sample("exam_suspicious")["proposed_c"] == "security_review"
        assert sample("link_failure")["proposed_c"] == "network_fault"
        before = client.get("/api/dashboard").json()
        assert client.post("/api/logout").is_success
    with live_server(db, port) as base, httpx.Client(base_url=base, trust_env=False) as client:
        assert client.get("/api/status").json() == {"setup_required": False, "authenticated": False}
        assert client.post("/api/login", json=credentials).is_success
        after = client.get("/api/dashboard").json()
        assert before["observations"] == after["observations"]
        assert before["incidents"] == after["incidents"]
        assert after["events"][0]["name"] == event["name"]
