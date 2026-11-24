from datetime import datetime, timedelta, timezone
import secrets
import time

import pytest
from fastapi.testclient import TestClient

from backend import assurance, edition_study, reliability
from backend.db import connect
from backend.main import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app(tmp_path / "campus.sqlite3")
    with TestClient(app,base_url="http://127.0.0.1") as test:
        response = test.post("/api/setup",json={"username":"assurance-admin","password":secrets.token_urlsafe(22)})
        assert response.is_success
        yield test


def post(client,path,body=None):
    response = client.post("/api/"+path,json=body or {})
    assert response.is_success,response.text
    return response.json()


def trial(client,**settings):
    obs = post(client,"simulate",{"scenario":"link_failure"})
    return post(client,"assurance/evaluate",{"observation_id":obs["id"],**settings})


def test_actual_assured_repair_same_case_memory_and_rollback(client):
    plan = trial(client)
    decision = plan["assurance"]["decision"]
    assert decision["state"] == "supported"
    assert plan["assurance"]["mirror"]["outcome"] == "consistent"
    assert plan["assurance"]["apre"]["used"] <= 3
    base = f"recovery/{plan['id']}/"
    assert client.post("/api/"+base+"execute").status_code == 409
    post(client,base+"approve",{"action":decision["recommended_action"]})
    outcome = post(client,base+"execute")
    assert outcome["verified"] and outcome["case_closed"]
    assert outcome["after"]["reachable_pairs"] == outcome["after"]["total_pairs"]
    history = client.get(f"/api/incidents/{plan['incident_id']}/history").json()
    assert history["recoveries"][0]["assurance"]["mirror"]["certificate_id"]
    assert post(client,base+"rollback")["rollback_metrics"] == plan["before"]
    assert post(client,base+"rollback")["status"] == "rolled_back"


def test_newer_evidence_invalidates_approval_and_audits_denial(client):
    plan = trial(client)
    base = f"recovery/{plan['id']}/"
    post(client,base+"approve",{"action":plan["recommended_action"]})
    post(client,"simulate",{"scenario":"normal"})
    response = client.post("/api/"+base+"execute")
    assert response.status_code == 409
    history = client.get("/api/assurance/history").json()["runs"][0]
    assert history["assurance"]["decision"]["state"] == "expired"
    assert history["assurance"]["decision"]["admissible_actions"] == []
    assert history["audit"][-1]["stage"] == "expired"
    assert history["status"] == "approved" and history["after"] is None
    assert client.post("/api/"+base+"execute").status_code == 409
    assert len(client.get("/api/assurance/history").json()["runs"][0]["audit"]) == len(history["audit"])


def test_policy_expiry_budget_and_simultaneous_runs(client):
    plan = trial(client,budget=0)
    assert plan["assurance"]["decision"]["state"] != "supported"
    assert client.post(f"/api/recovery/{plan['id']}/approve",json={"action":"backup_path"}).status_code == 409
    plan = trial(client)
    assert client.patch("/api/services/exam",json={"criticality":"high"}).is_success
    assert client.post(f"/api/recovery/{plan['id']}/approve",json={"action":"backup_path"}).status_code == 409
    assert client.patch("/api/services/exam",json={"criticality":"critical"}).is_success
    plan = trial(client)
    with connect(client.app.state.db_path) as db:
        db.execute("UPDATE assurance_decisions SET expires_at='2000-01-01T00:00:00Z' WHERE run_id=?",(plan["id"],))
    assert client.post(f"/api/recovery/{plan['id']}/approve",json={"action":"backup_path"}).status_code == 409
    plan = trial(client)
    parallel = post(client,"lab/runs",{"profile":"healthy","seed":7})
    post(client,f"lab/runs/{parallel['id']}/advance",{"steps":1})
    post(client,f"recovery/{plan['id']}/approve",{"action":plan["recommended_action"]})
    assert post(client,f"recovery/{plan['id']}/execute")["verified"]


def test_mirror_inconsistency_rejects_decision(client,monkeypatch):
    real = assurance.mirror.audit
    def inconsistent(*args,**kwargs):
        report = real(*args,**kwargs)
        report.update(outcome="inconsistent",certificate_id="test-inconsistent")
        return report
    monkeypatch.setattr(assurance.mirror,"audit",inconsistent)
    plan = trial(client)
    assert plan["assurance"]["decision"]["state"] == "rejected"
    assert client.post(f"/api/recovery/{plan['id']}/approve",json={"action":"backup_path"}).status_code == 409


def test_supplied_flows_missingness_labels_and_separate_drift(client):
    assert client.get("/api/assurance/reliability").json()["collector"]["state"] == "unavailable"
    stamp = datetime.now(timezone.utc)-timedelta(seconds=100)
    sample = {"service_id":"exam","source":"encrypted_flow_summary","observed_at":stamp.isoformat(),
              "features":{"flows_per_sec":60,"failed_ratio":.03,"unique_destinations":12,"mean_bytes_per_flow":900}}
    first = post(client,"assurance/flows",sample)
    assert post(client,"assurance/flows",sample)["id"] == first["id"]
    post(client,f"assurance/flows/{first['id']}/label",{"label":"ordinary"})
    assert client.post(f"/api/assurance/flows/{first['id']}/label",json={"label":"suspicious"}).status_code==409
    changed = {**sample,"features":{**sample["features"],"flows_per_sec":65}}
    assert client.post("/api/assurance/flows",json=changed).status_code==409
    for i in range(1,32):
        sample["observed_at"] = (stamp+timedelta(seconds=i)).isoformat()
        post(client,"assurance/flows",sample)
    state = client.get("/api/assurance/reliability").json()
    assert state["counts"] == {"simulated":0,"submitted":32,"labeled":1}
    assert state["collector"]["state"] == "recent"
    assert len(state["drift"]["rows"]) == 4
    assert state["performance"]["state"] == "insufficient_evidence"
    assert client.get("/api/dashboard").json()["observations"] == []


def test_optional_messages_and_protected_endpoints(client,monkeypatch):
    assert client.post("/api/assurance/message-review",json={"text":"send OTP urgent"}).status_code==409
    monkeypatch.setenv("SENTRAVYON_MESSAGE_REVIEW","1")
    reviewed = post(client,"assurance/message-review",{"text":"Urgent! OTP bhejein"})
    assert reviewed["state"]=="review" and reviewed["stored"] is False
    assert post(client,"assurance/message-review",{"text":"Meeting at 10 am"})["state"]=="no_configured_cues"
    post(client,"logout")
    assert client.get("/api/assurance/reliability").status_code==401
    assert client.post("/api/assurance/evaluate",json={"observation_id":1}).status_code==401


def test_monitoring_respects_promoted_model_threshold():
    assert reliability.measures([(.6,1),(.3,0)],threshold=.75)["confusion_matrix"] == [[1,0],[1,0]]


def test_latest_research_job_recovers_stopped_worker(client):
    latest = "/api/assurance/study-jobs/latest"
    assert client.get(latest).json() == {"job": None}
    with connect(client.app.state.db_path) as db:
        db.execute("""INSERT INTO research_jobs(actor_id,created_at,updated_at,reduced,status,phase)
                      VALUES(1,'2000-01-01','2000-01-01',0,'running','queued')""")
    restored = client.get(latest).json()["job"]
    assert restored["status"] == "failed" and restored["phase"] == "worker heartbeat expired"
    assert client.get(f"/api/assurance/study-jobs/{restored['id']}").json() == restored


def test_research_job_cancellation_and_single_worker(client,monkeypatch):
    def slow(reduced,step):
        for _ in range(100):
            step("controlled cancellation")
            time.sleep(.01)
        return {"finished":True}
    monkeypatch.setattr(edition_study,"build",slow)
    task = post(client,"assurance/study-jobs",{"reduced":True})
    again = post(client,"assurance/study-jobs",{"reduced":True})
    assert task["id"]==again["id"]
    post(client,f"assurance/study-jobs/{task['id']}/cancel")
    for _ in range(100):
        current = client.get(f"/api/assurance/study-jobs/{task['id']}").json()
        if current["status"]=="cancelled":
            break
        time.sleep(.01)
    assert current["status"]=="cancelled" and current["result"] is None
