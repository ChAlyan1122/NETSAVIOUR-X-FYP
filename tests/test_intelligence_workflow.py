from concurrent.futures import ThreadPoolExecutor
import json
import secrets
import sqlite3

from fastapi.testclient import TestClient
import pytest

from backend.db import MIGRATIONS, initialize
from backend.main import create_app


@pytest.fixture
def session(tmp_path):
    with TestClient(create_app(tmp_path / "lab.sqlite3"), base_url="http://127.0.0.1") as client:
        assert client.post("/api/setup", json={"username":"researcher","password":secrets.token_urlsafe(22)}).is_success
        yield client


def post(client, route, **body):
    response = client.post("/api/" + route, json=body)
    assert response.is_success, response.text
    return response.json()


def test_timed_lab_forecast_to_recovery_and_audited_rollback(session):
    run = post(session,"lab/runs",profile="link_failure",seed=42,horizon_seconds=30)
    path = f"lab/runs/{run['id']}/advance"
    first = post(session,path,steps=24,expected_step=0)["observations"]
    assert [s["fault_forecast"]["status"] for s in first[:3]] == ["unknown"] * 3
    assert any(row["fault_forecast"]["risk_level"] == "high" for row in first)
    assert session.post("/api/"+path,json={"steps":1,"expected_step":0}).status_code == 409
    later = post(session,path,steps=6,expected_step=24)["observations"]
    fault = later[-1]
    timeline = session.get(f"/api/lab/runs/{run['id']}/observations").json()["observations"]
    assert [item["lab_step"] for item in timeline] == list(range(1,31))
    assert timeline[-1]["incident_id"] == fault["incident_id"]
    assert session.get("/api/lab/runs/99999/observations").status_code == 404
    assert fault["fault_forecast"]["status"]=="already_down"
    assert fault["diagnosis"]["causes"][0]["component"]=="primary"
    assert set(fault["diagnosis"]["affected_services"])=={"exam","records"}
    assert len({r["incident_id"] for r in later[-3:]}) == 1
    case_url = f"/api/incidents/{fault['incident_id']}/history"
    case = session.get(case_url).json()
    assert case["incident"]["pattern"]=="persistent"
    assert case["incident"]["observation_count"] == len(case["evidence"]) >= 3
    assert case["incident"]["priority_score"] == fault["diagnosis"]["priority"]["score"]
    trial = post(session,"recovery/evaluate",observation_id=fault["id"])
    assert len(trial["candidates"]) == 5
    base = f"recovery/{trial['id']}/"
    assert session.post("/api/"+base+"execute",json={}).status_code == 409
    assert session.post("/api/"+base+"approve",json={"action":"unknown"}).status_code == 422
    post(session,base+"approve",action=trial["recommended_action"])
    separate = post(session,"lab/runs",profile="healthy",seed=13,horizon_seconds=60)
    post(session,f"lab/runs/{separate['id']}/advance",steps=1)
    executed = post(session,base+"execute")
    assert executed["verified"] and executed["case_closed"]
    assert executed["after"]["reachable_pairs"] > executed["before"]["reachable_pairs"]
    assert session.get(case_url).json()["incident"]["status"] == "resolved"
    rolled = post(session,base+"rollback")
    assert rolled["current_topology"] == rolled["before_topology"]
    case = session.get(case_url).json()
    assert case["incident"]["status"] == "open"
    assert case["recoveries"][0]["status"] == "rolled_back"
    assert case["observation"]["topology_snapshot"] == fault["topology_snapshot"]
    post(session,"logout")
    for operation in ("execute","approve","rollback"):
        assert session.post("/api/"+base+operation,json={"action":"backup_path"}).status_code == 401


def test_correlation_stream_boundaries_and_legacy_priority(session):
    def sample(name):
        return post(session,"simulate",scenario=name)
    a, b = sample("link_failure"), sample("link_failure")
    assert a["incident_id"]==b["incident_id"]
    assert b["fault_forecast"]["probability"] is None
    assert sample("normal")["incident_id"] is None
    c = sample("link_failure")
    assert c["incident_id"]!=a["incident_id"]
    assert sample("server_down")["incident_id"]!=c["incident_id"]
    response = session.patch("/api/services/exam",json={"criticality":"low"})
    assert response.is_success and response.json()["priority"] == 3
    low = sample("link_failure")
    assert low["diagnosis"]["priority"]["score"] < a["diagnosis"]["priority"]["score"]
    assert session.patch("/api/services/exam",json={"priority":1}).json()["criticality"]=="critical"
    other = post(session,"lab/runs",profile="healthy",seed=4,horizon_seconds=60)
    rows = post(session,f"lab/runs/{other['id']}/advance",steps=4)["observations"]
    assert rows[3]["fault_forecast"]["status"] == "scored"
    assert rows[0]["fault_forecast"]["status"] == "unknown" and rows[0]["lab_step"]==1
    manual = sample("normal")
    assert manual["fault_forecast"]["status"]=="unknown"
    studies = session.get("/api/reports/advanced").json()
    assert {h["horizon_seconds"] for h in studies["forecast"]["horizons"]}=={30,60}
    assert studies["recovery"]["windows"] > 0


def test_forecast_only_incident_remembers_why_it_opened(session):
    run = post(session, "lab/runs", profile="congestion", seed=0, horizon_seconds=60)
    path = f"lab/runs/{run['id']}/advance"
    post(session, path, steps=24)
    row = post(session, path, steps=1)["observations"][0]
    assert row["assessment"]["classification"] == "ordinary"
    assert row["incident_disposition"] == "predicted_risk"
    history = session.get(f"/api/incidents/{row['incident_id']}/history").json()
    assert history["incident"]["severity"] == "warning"
    assert history["evidence"][-1]["incident_disposition"] == "predicted_risk"
    assert history["evidence"][-1]["classification"] == "ordinary"


def test_upgrades_populated_v1_without_changing_original_evidence(tmp_path):
    path = tmp_path/"v1.sqlite3"
    before = json.dumps({"source":"simulated","assessment":{"classification":"network_fault"}})
    stamp = "2026-01-01T00:00:00Z"
    with sqlite3.connect(path) as db:
        db.executescript((MIGRATIONS/"001_initial.sql").read_text())
        db.execute("PRAGMA user_version=1")
        db.execute("INSERT INTO observations VALUES(7,?,'simulated','link_failure','exam',?)",(stamp,before))
        db.execute("""INSERT INTO incidents(id,timestamp,observation_id,service_id,classification,severity,status,action)
                      VALUES(11,?,7,'exam','network_fault','critical','investigating','Existing review')""",(stamp,))
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert all(result==path for result in pool.map(initialize,[path,path]))
    with sqlite3.connect(path) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0]==len(list(MIGRATIONS.glob("[0-9][0-9][0-9]_*.sql")))
        assert db.execute("PRAGMA foreign_key_check").fetchall()==[]
        assert db.execute("SELECT payload FROM observations WHERE id=7").fetchone()==(before,)
        assert db.execute("SELECT * FROM incident_observations").fetchall()==[(7,11)]
        assert db.execute("SELECT last_seen,action FROM incidents WHERE id=11").fetchone()==(stamp,"Existing review")
