from copy import deepcopy
from datetime import datetime, timedelta, timezone
import secrets
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest

from backend import mirror, receipts
from backend.db import connect, initialize, transaction, utc_stamp
from backend.evidence_study import scenario, sensitive_control


@pytest.fixture
def lab(tmp_path):
    db = connect(initialize(tmp_path/"evidence.sqlite3"))
    with transaction(db, write=True):
        db.execute("INSERT INTO users VALUES (1,'researcher','inactive',?)",(utc_stamp(),))
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def session(tmp_path):
    from backend.main import create_app
    with TestClient(create_app(tmp_path/"campus.sqlite3"), base_url="http://127.0.0.1") as client:
        assert client.post("/api/setup", json={"username":"researcher","password":secrets.token_urlsafe(23)}).is_success
        yield client


def attempt():
    return {"attempt_id":str(uuid4()), "service_id":"exam"}


def test_delayed_sync_counts_categories_without_confusing_missing_evidence(session):
    paths = [attempt() for _ in range(4)]
    when = utc_stamp()
    for data in paths[:2]:
        assert session.post("/api/ghost/probe",json=data).json()["new"]
        assert not session.post("/api/ghost/probe",json=data).json()["new"]
    records = [{**paths[0],"client_at":when},{**paths[2],"client_at":when}, paths[3]]
    for _ in range(2):
        assert len(session.post("/api/ghost/sync",json={"records":records}).json()["accepted"])==3
    summary = session.get("/api/ghost/summary?service_id=exam").json()
    assert summary["counts"] == {"matched":1,"client_only":1,"server_only":1,"incomplete":1}
    assert summary["intent_debt"] == summary["weights"]["critical"]
    assert summary["server_receipts"] == 2 and summary["estimated_invisible_demand"] is None
    assert session.post("/api/ghost/probe",json=paths[2]).status_code == 200
    assert session.get("/api/ghost/summary").json()["intent_debt"] == 0


def test_scope_conflict_is_atomic_and_claims_are_immutable(session):
    old, candidate = attempt(), attempt()
    assert session.post("/api/ghost/probe",json=old).is_success
    assert session.post("/api/ghost/sync",json={"records":[candidate,{**old,"service_id":"records"}]}).status_code==409
    assert len(session.get("/api/ghost/summary").json()["latest"]) == 1
    assert session.post("/api/ghost/sync",json={"records":[candidate]}).is_success
    assert session.post("/api/ghost/sync",json={"records":[{**candidate,"client_at":utc_stamp()}]}).status_code==409
    assert session.post("/api/ghost/sync",json={"records":[{**attempt(),"request_body":"private"}]}).status_code==422
    assert session.post("/api/ghost/sync",json={"records":[{**attempt(),"client_at":"2026-01-01T01:02:03"}]}).status_code==422
    assert session.post("/api/ghost/probe",json={**old,"service_id":"unknown"}).status_code==422


def test_expiry_clock_skew_and_capacity(lab, monkeypatch):
    now = datetime.now(timezone.utc)
    first = attempt()
    with transaction(lab, write=True):
        receipts.write(lab, **first, uid=1, side="client", client_at=utc_stamp(now+timedelta(hours=4)), now=now)
        assert receipts.summary(lab, now=now)["counts"]["incomplete"]==1
        monkeypatch.setattr(receipts, "MAX_ACTIVE", 1)
        assert receipts.write(lab, **first, uid=1, side="server", now=now)
        from fastapi import HTTPException
        with pytest.raises(HTTPException) as exc:
            receipts.write(lab, **attempt(), uid=1, side="server", now=now)
        assert exc.value.status_code==429
        later=now+timedelta(days=8)
        assert not receipts.summary(lab, now=later)["latest"]
        receipts.prune(lab,later)
        assert lab.execute("SELECT count(*) FROM ghost_attempts").fetchone()[0]==0


@pytest.mark.parametrize("name", mirror.TRANSFORMS)
def test_real_models_preserve_each_declared_contract_and_inputs(lab,name):
    obs, graph = scenario(lab,"link_failure",31)
    original = deepcopy(graph)
    cert = mirror.audit(obs,graph,name,31)
    assert cert["outcome"]=="consistent", cert["reason"]
    assert cert["original_output"] == cert["mirrored_output"]
    assert cert["original_output"]["recommended_action"] == "backup_path"
    assert cert["original_output"]["causes"][0][0]=="primary"
    assert cert["certificate_id"] == mirror.audit(obs,graph,name,31)["certificate_id"]
    assert graph == original


def test_invalid_role_link_policy_and_reserved_identity_changes(lab):
    obs, graph = scenario(lab,"normal",1)
    changed, mapping = mirror.transform(graph,"topology_relabel",17)
    changed["devices"][0]["role"]="gateway"
    assert not mirror.equivalent(graph,changed,"topology_relabel",mapping)
    renamed = mirror.rename(graph,{"server":"renamed-server"})
    assert not mirror.equivalent(graph,renamed,"topology_relabel",{"server":"renamed-server"})
    changed, mapping = mirror.transform(graph,"row_order",17)
    changed["links"].pop()
    assert not mirror.equivalent(graph,changed,"row_order",mapping)
    assert mirror.audit(obs,graph,expected_model="a"*64)["outcome"]=="invalid_contract"
    assert mirror.audit(obs,graph,expected_policy="b"*64)["outcome"]=="invalid_contract"
    assert mirror.audit(obs,graph,transformation="privilege_change")["outcome"]=="invalid_contract"
    missing = {**obs,"features":{}}
    assert mirror.audit(missing,graph)["outcome"]=="unavailable"


@pytest.mark.parametrize("field", ["probability", "recommended_action"])
def test_seeded_positive_controls_localize_identifier_sensitive_field(lab,field):
    obs, graph = scenario(lab,"link_failure",4)
    cert = mirror.audit(obs,graph,_evaluate=sensitive_control(field))
    assert cert["outcome"]=="inconsistent"
    assert [r["field"] for r in cert["discrepancies"]]==[field]
    assert list(cert["counterexample"]["mapping"])==["teacher"]


def test_certificates_persist_replay_and_require_admin(session):
    oid = session.post("/api/simulate",json={"scenario":"server_down"}).json()["id"]
    payload = {"observation_id":oid,"seed":21,"transformation":"topology_relabel"}
    cert = session.post("/api/same-net/audit",json=payload).json()
    assert cert["outcome"]=="consistent"
    ref = "/api/same-net/certificates/" + cert["certificate_id"]
    assert session.get(ref).json()==cert
    assert session.post(ref+"/replay").json()["identical"]
    assert session.post("/api/same-net/audit",json=payload).json()==cert
    assert len(session.get("/api/same-net/history").json()["certificates"])==1
    assert session.post("/api/same-net/audit",json={**payload,"transformation":"alter_role"}).status_code==422
    assert session.post("/api/same-net/audit",json=payload,headers={"Origin":"https://foreign.invalid"}).status_code==403
    assert session.post("/api/logout").is_success
    for path in ("/api/same-net/history","/api/ghost/summary",ref):
        assert session.get(path).status_code==401
    assert session.post("/api/ghost/probe",json=attempt()).status_code==401
    assert session.post("/api/same-net/audit",json=payload).status_code==401
