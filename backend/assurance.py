"""Transactional decision assurance over the existing, isolated campus graph."""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import hashlib
import json

from fastapi import HTTPException

from . import assurance_graph, mirror, receipts, recovery_graph
from .db import transaction, utc_stamp
from .ml.engine import load_model
from .ml.forecast.inference import load_bundle
from .policy import RULES


def digest(data):
    raw = json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(raw).hexdigest()


def _inventory(db):
    return {name: [dict(row) for row in db.execute(f"SELECT * FROM {name} ORDER BY id")]
            for name in ("services", "devices", "links")}


def _dependencies(db, observation):
    newest = db.execute(
        "SELECT max(id) FROM observations WHERE service_id=? AND lab_run_id IS ?",
        (observation["service_id"], observation["lab_run_id"]),
    ).fetchone()[0]
    try:
        model = load_model()["artifact_sha256"]
    except (KeyError, OSError, ValueError):
        model = None
    saved = json.loads(observation["payload"])
    forecast_hash = None
    if saved.get("fault_forecast",{}).get("status") == "scored":
        try:
            forecast_hash = load_bundle()["model_sha256"]
        except (OSError,ValueError,KeyError):
            forecast_hash = "unavailable"
    return {
        "latest_stream_observation": newest, "snapshot_sha256": digest(json.loads(observation["payload"])),
        "inventory_sha256": digest(_inventory(db)), "security_model": model,
        "fault_model": forecast_hash, "decision_code_sha256": mirror.code_id(),
        "policy_sha256": digest([recovery_graph.policy_fingerprint(), RULES, assurance_graph.POLICY]),
        "contract": "SVRDP-campus-v1",
    }


def for_run(db, run_id):
    row = db.execute("""SELECT d.*,r.status AS trial_status FROM assurance_decisions d
                        JOIN recovery_runs r ON r.id=d.run_id WHERE run_id=?""", (run_id,)).fetchone()
    if row is None:
        return None
    result = json.loads(row["report"])
    stage, reason = row["stage"], row["reason"]
    if stage in {"approved","supported"} and row["trial_status"] in {"evaluated","approved"}:
        source = db.execute("SELECT * FROM observations WHERE id=?",(row["observation_id"],)).fetchone()
        if utc_stamp()>=row["expires_at"] or digest(_dependencies(db,source))!=row["fingerprint"]:
            stage,reason = "expired","Evidence or policy changed, or the approval window elapsed. Evaluate again."
    decision = result["decision"]
    if stage != decision["stages"][-1]:
        decision["stages"].append(stage)
    decision.update(state=stage, reason=reason, expires_at=row["expires_at"], trial_status=row["trial_status"])
    if stage in {"expired", "rejected"}:
        result["decision"].update(recommended_action="defer", admissible_actions=[])
    return result


def mark(db, run_id, stage, reason):
    db.execute("UPDATE assurance_decisions SET stage=?,reason=? WHERE run_id=?", (stage, reason, run_id))


def attach(db, run_id, row, obs, graph, candidates, uid, settings):
    budget, minimum = settings
    obs = {**obs, "id": row["id"], "timestamp": row["timestamp"], "service_id": row["service_id"]}
    report = assurance_graph.analyze(obs, graph, candidates, budget=budget, minimum_survivability=minimum)
    deps = _dependencies(db, row)
    from .recovery import _past_outcomes
    case_id = db.execute("SELECT incident_id FROM recovery_runs WHERE id=?",(run_id,)).fetchone()[0]
    certificate = mirror.audit(obs, graph, history=_past_outcomes(db,row["id"],case_id))
    mirror.persist(db, certificate, uid)
    report["mirror"] = certificate
    report["ghost"] = receipts.summary(db, service_id=row["service_id"])
    contradiction = report["contramind"]
    permissible = {r["action"] for r in report["rise"]["rows"] if r["admissible"]}
    actions = [r["action"] for r in candidates if r["action"] in permissible
               and r["action"] in contradiction["recommended_actions"]]
    state, reason = contradiction["state"], contradiction["reason"]
    current_services = {s["id"]: s["criticality"] for s in _inventory(db)["services"]}
    collected = datetime.fromisoformat(obs.get("collected_at") or row["timestamp"])
    old = collected.tzinfo is None or (datetime.now(timezone.utc)-collected).total_seconds() > 900
    if old:
        state, reason = "expired", "The saved evidence exceeds the fifteen-minute review interval. Collect a new window."
    elif deps["latest_stream_observation"] != row["id"]:
        state, reason = "expired", "A newer observation exists in this service and stream."
    elif any(current_services.get(s["id"]) != s["criticality"] for s in graph["services"]):
        state, reason = "expired", "Service criticality changed since collection. Collect a new window."
    elif certificate["outcome"] == "inconsistent":
        state, reason = "rejected", "The validated semantic mirror produced a different decision."
    elif state == "supported" and certificate["outcome"] != "consistent":
        state, reason = "insufficient_evidence", "The required structural mirror could not be verified."
    elif state == "supported" and not actions:
        state, reason = "rejected", "No supported action meets the selected survivability floor."
    if state != "supported":
        actions = []
    expiration = utc_stamp(datetime.now(timezone.utc) + timedelta(minutes=15))
    report["decision"] = {
        "state": state, "reason": reason, "admissible_actions": actions,
        "recommended_action": actions[0] if actions else "defer", "observation_id": row["id"],
        "experiment_budget": budget, "minimum_survivability": minimum, "dependencies": deps,
        "expires_at": expiration, "stages": ["proposed", "under_evaluation", state],
    }
    db.execute("INSERT INTO assurance_decisions VALUES(?,?,?,?,?,?,?)",
               (run_id, row["id"], digest(deps), expiration, state, reason, json.dumps(report, allow_nan=False)))


@contextmanager
def checked_write(db, run_id, action, required, operation, uid):
    """Persist invalidation while holding the same lock used by the mutation."""
    denial = None
    with transaction(db, write=True):
        ticket = db.execute("SELECT * FROM assurance_decisions WHERE run_id=?", (run_id,)).fetchone()
        run = db.execute("SELECT * FROM recovery_runs WHERE id=?", (run_id,)).fetchone()
        checkable = run and run["status"] in {"evaluated", "approved"}
        if required and checkable and not ticket:
            denial = "This trial predates decision assurance. Evaluate its observation again."
        if ticket and checkable:
            observed = db.execute("SELECT * FROM observations WHERE id=?", (ticket["observation_id"],)).fetchone()
            expired = utc_stamp() >= ticket["expires_at"] or digest(_dependencies(db, observed)) != ticket["fingerprint"]
            if expired and ticket["stage"] != "expired":
                denial = "Evidence, policy or model changed, or the approval window elapsed. Evaluate again."
                mark(db, run_id, "expired", denial)
                db.execute("INSERT INTO recovery_audit(run_id,user_id,at,stage,detail) VALUES(?,?,?,'expired',?)",
                           (run_id, uid, utc_stamp(), denial))
            elif ticket["stage"] not in {"approved", "supported"}:
                denial = ticket["reason"]
            elif operation == "approve" and action not in json.loads(ticket["report"])["decision"]["admissible_actions"]:
                denial = "The selected action did not pass this decision's recovery gates."
        if not denial:
            yield
    if denial:
        raise HTTPException(409, denial)
