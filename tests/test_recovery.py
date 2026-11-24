import json
import secrets

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from backend import recovery, recovery_graph, simulator
from backend.db import connect, initialize, transaction, utc_stamp


@pytest.fixture
def lab(tmp_path):
    db = connect(initialize(tmp_path / "recovery.sqlite3"))
    try:
        with transaction(db, write=True):
            db.execute("INSERT INTO users(username,password_hash,created_at) VALUES(?,?,?)",
                       ("lab-admin", "unused-test-hash", utc_stamp()))
        yield db
    finally:
        db.close()


def observation(db, scenario, classification="network_fault", saved=True):
    data = simulator.sample(scenario, 42)
    data["assessment"] = {"classification":classification}
    devices, links, services = simulator.topology(db, data)
    data["service_snapshot"] = services
    data["source"] = "simulated"
    if saved:
        data["topology_snapshot"] = {"devices":devices, "links":links, "services":services}
    with transaction(db, write=True):
        stamp = utc_stamp()
        oid = db.execute("""INSERT INTO observations(timestamp,source,scenario,service_id,payload)
                         VALUES(?,'simulated',?,'exam',?)""", (stamp,scenario,json.dumps(data))).lastrowid
        cid = db.execute("""INSERT INTO incidents(timestamp,observation_id,service_id,classification,severity,last_observation_id)
                         VALUES(?,?,'exam',?,'critical',?)""", (stamp,oid,classification,oid)).lastrowid
        db.execute("INSERT INTO incident_observations VALUES(?,?)", (oid,cid))
    return oid, cid


@pytest.mark.parametrize("scenario,action,reachable", [
    ("link_failure","backup_path",3), ("server_down","restart_server",3),
    ("device_offline","reconnect_client",6), ("congestion","defer",9),
])
def test_rank_and_independent_measurements(lab, scenario, action, reachable):
    oid,_ = observation(lab, scenario)
    run = recovery.evaluate(lab, oid, 1)
    assert run["recommended_action"] == action
    assert run["before"]["reachable_pairs"] == reachable
    assert all(c["before"] == run["before"] for c in run["candidates"])
    assert len(run["candidates"]) == 5 and run["after"] is None
    if action != "defer":
        assert run["candidates"][0]["after"]["reachable_pairs"] == 9


def test_approval_verification_idempotence_rollback_and_closed_case(lab):
    oid,cid = observation(lab, "link_failure")
    trial = recovery.evaluate(lab, oid, 1)
    rid = trial["id"]
    with pytest.raises(HTTPException, match="approval"):
        recovery.execute(lab, rid, 1)
    for action in ("external-command","restart_server"):
        with pytest.raises(HTTPException):
            recovery.approve(lab, rid, action, 1)
    assert recovery.approve(lab,rid,"backup_path",1)["status"] == "approved"
    result = recovery.execute(lab,rid,1)
    assert result["verified"] and result["case_closed"] and result["duration_ms"] >= 0
    assert result["after"]["critical_availability"] == 1
    assert result == recovery.execute(lab,rid,1)
    assert lab.execute("SELECT status FROM incidents WHERE id=?",(cid,)).fetchone()[0] == "resolved"
    obs = json.loads(lab.execute("SELECT payload FROM observations WHERE id=?",(oid,)).fetchone()[0])
    assert obs["topology_snapshot"] == result["before_topology"]
    rolled = recovery.rollback(lab,rid,1)
    assert rolled["rollback_metrics"] == rolled["before"]
    assert rolled["current_topology"] == trial["before_topology"]
    assert not rolled["case_closed"] and rolled["status"] == "rolled_back"
    assert [e["stage"] for e in rolled["audit"]] == ["evaluated","approved","executed","rolled_back"]
    assert recovery.rollback(lab,rid,1) == rolled
    assert lab.execute("SELECT status FROM incidents WHERE id=?",(cid,)).fetchone()[0] == "open"
    newer,_ = observation(lab,"link_failure")
    again = recovery.evaluate(lab,newer,1)
    assert again["candidates"][0]["history"]["rolled_back"] == 1
    assert recovery.history(lab,cid)[0]["id"] == rid


def test_failed_execution_recorded_and_restorable(lab, monkeypatch):
    oid,_ = observation(lab, "server_down")
    trial = recovery.evaluate(lab,oid,1)
    recovery.approve(lab,trial["id"],"restart_server",1)
    def failed(*args):
        raise ValueError("Induced isolated simulator failure")
    monkeypatch.setattr(recovery_graph, "apply_action", failed)
    result = recovery.execute(lab,trial["id"],1)
    assert result["status"] == "failed" and not result["verified"]
    assert not result["case_closed"]
    assert result["audit"][-1]["stage"] == "failed"
    restored = recovery.rollback(lab,trial["id"],1)
    assert restored["rollback_metrics"] == trial["before"]


def test_older_case_or_security_case_cannot_be_auto_closed(lab):
    oid,_ = observation(lab,"server_down", saved=False)
    run = recovery.evaluate(lab,oid,1)
    assert "Reconstructed" in run["provenance"]
    recovery.approve(lab,run["id"],"restart_server",1)
    other,_ = observation(lab,"link_failure",classification="security_review")
    assert not recovery.execute(lab,run["id"],1)["case_closed"]
    run = recovery.evaluate(lab,other,1)
    recovery.approve(lab,run["id"],"backup_path",1)
    assert not recovery.execute(lab,run["id"],1)["case_closed"]


def test_invalid_snapshot_rejected_without_persisting_trial(lab):
    oid,_=observation(lab,"link_failure")
    lab.execute("UPDATE observations SET payload=json_set(payload,'$.topology_snapshot.links[0].source','missing') WHERE id=?",(oid,))
    lab.commit()
    with pytest.raises(HTTPException) as err:
        recovery.evaluate(lab,oid,1)
    assert err.value.status_code == 422
    assert recovery.history(lab) == []


def test_trial_sensitivity_to_service_criticality(lab):
    oid,_ = observation(lab,"link_failure")
    base = recovery.evaluate(lab,oid,1)["before_topology"]
    first = recovery_graph.compare(base)[0]
    for service in base["services"]:
        service["criticality"] = "critical" if service["id"] == "internet" else "low"
    revised = recovery_graph.compare(base)[0]
    assert first["restored_pairs"] == revised["restored_pairs"]
    assert first["score"] > revised["score"]
    assert revised["before"]["critical_availability"] == 1


def test_api_rejects_unauthorized_execution_and_keeps_audit_after_reopen(tmp_path):
    from backend.main import create_app
    path = tmp_path/"api-recovery.sqlite3"
    credentials = {"username":"trial-admin", "password":secrets.token_urlsafe(24)}
    with TestClient(create_app(path),base_url="http://127.0.0.1") as client:
        assert client.get("/api/recovery/history").status_code == 401
        assert client.post("/api/recovery/1/execute").status_code == 401
        assert client.post("/api/setup",json=credentials).status_code == 201
        obs = client.post("/api/simulate",json={"scenario":"server_down"}).json()
        response = client.post("/api/recovery/evaluate",json={"observation_id":obs["id"]})
        assert response.status_code == 201, response.text
        r = response.json()
        endpoint = f"/api/recovery/{r['id']}"
        assert client.post(endpoint+"/execute").status_code == 409
        assert client.post(endpoint+"/approve",json={"action":"external-command"}).status_code == 422
        assert client.post(endpoint+"/approve",json={"action":"restart_server"},
                           headers={"origin":"https://other.invalid"}).status_code == 403
        assert client.post(endpoint+"/approve",json={"action":"restart_server"}).status_code == 200
        assert client.post(endpoint+"/execute").json()["verified"] is True
    with TestClient(create_app(path),base_url="http://127.0.0.1") as client:
        assert client.post("/api/login",json=credentials).is_success
        case = client.get(f"/api/incidents/{r['incident_id']}/history").json()
        assert case["recoveries"][0]["status"] == "executed"
        assert client.post(endpoint+"/rollback").json()["status"] == "rolled_back"
        dashboard = client.get("/api/dashboard").json()
        assert dashboard["observations"][0]["server_up"] is False
        assert client.get("/api/reports/advanced").json()["recovery"]["windows"] == 864


def test_manual_review_survives_later_twin_rollback(lab):
    oid,cid = observation(lab,"link_failure")
    trial = recovery.evaluate(lab,oid,1)
    recovery.approve(lab,trial["id"],"backup_path",1)
    recovery.execute(lab,trial["id"],1)
    with transaction(lab, write=True):
        lab.execute("UPDATE incidents SET action='Independent administrator review' WHERE id=?",(cid,))
        lab.execute("""INSERT INTO incident_actions(incident_id,user_id,timestamp,status,action,result)
                     VALUES(?,1,?,'resolved','Independent administrator review','Separate evidence')""",
                    (cid,utc_stamp()))
    recovery.rollback(lab,trial["id"],1)
    case = lab.execute("SELECT * FROM incidents WHERE id=?",(cid,)).fetchone()
    assert case["status"]=="resolved" and case["action"]=="Independent administrator review"
