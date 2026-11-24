"""Evaluate, approve and execute allowlisted changes on persisted, isolated graph copies."""
import json
import logging
from pathlib import Path
from time import perf_counter_ns

from fastapi import HTTPException

from . import recovery_graph as graph
from .db import transaction, utc_stamp
from .ml.engine import load_model


LOGGER = logging.getLogger(__name__)


def _row(db, run_id):
    row = db.execute("SELECT * FROM recovery_runs WHERE id=?", (run_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Recovery trial was not found.")
    return row


def _log(db, run_id, uid, stage, detail):
    db.execute("INSERT INTO recovery_audit(run_id,user_id,at,stage,detail) VALUES(?,?,?,?,?)",
               (run_id, uid, utc_stamp(), stage, detail))


def _view(db, row):
    run = dict(row)
    run.update(json.loads(run.pop("data")))
    run.pop("previous_case_state", None)
    run["audit"] = [dict(a) for a in db.execute(
        "SELECT at,user_id,stage,detail FROM recovery_audit WHERE run_id=? ORDER BY id", (row["id"],)
    )]
    from . import assurance
    record = assurance.for_run(db, row["id"])
    if record:
        run["assurance"] = record
        run["recommended_action"] = record["decision"]["recommended_action"]
    return run


def _past_outcomes(db, observation_id, incident_id):
    """Prior terminal trials with the same service and recorded incident class."""
    if incident_id is None:
        return {}
    past = db.execute(
        """SELECT r.selected_action,r.status,count(*) AS n FROM recovery_runs r
           JOIN incidents p ON p.id=r.incident_id JOIN incidents current ON current.id=?
           WHERE r.observation_id < ? AND p.id<>current.id AND p.service_id=current.service_id
             AND p.classification=current.classification AND r.status IN ('executed','failed','rolled_back')
           GROUP BY r.selected_action,r.status""", (incident_id, observation_id)
    )
    counts = {}
    for row in past:
        action = row["selected_action"]
        buckets = counts.setdefault(action, {"verified": 0, "failed": 0, "rolled_back": 0})
        buckets["verified" if row["status"] == "executed" else row["status"]] = row["n"]
    return counts


def evaluate(db, observation_id, uid, assurance_settings=None):
    with transaction(db, write=True):
        row = db.execute("SELECT * FROM observations WHERE id=?", (observation_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "Observation was not found.")
        if row["source"] != "simulated":
            raise HTTPException(422, "Select a simulated observation for a recovery experiment.")
        obs = json.loads(row["payload"])
        ref = db.execute("SELECT incident_id FROM incident_observations WHERE observation_id=?",
                         (observation_id,)).fetchone()
        case_id = ref["incident_id"] if ref else None
        try:
            before_graph, provenance = graph.snapshot(db, obs)
            candidates = graph.compare(before_graph, _past_outcomes(db, observation_id, case_id))
        except (ValueError, KeyError, TypeError) as error:
            LOGGER.warning("Invalid simulated topology for observation %d", observation_id)
            raise HTTPException(422, "A complete, valid simulated topology is required.") from error
        best = candidates[0]
        data = {
            "recommended_action": best["action"], "before": best["before"], "after": None,
            "before_topology": before_graph, "current_topology": before_graph, "candidates": candidates,
            "verified": None, "duration_ms": None, "reason": best["reason"], "provenance": provenance,
            "scoring_policy": graph.scoring_policy()["version"],
            "policy_sha256": graph.policy_fingerprint(),
            "metric_scope": "Graph reachability from three campus client roles. Application response time, throughput and packet loss after a change are unmeasured.",
            "baseline_telemetry": {k: obs.get(k) for k in ("latency_ms", "packet_loss_pct", "traffic_mbps")},
            "closure_action_id": None, "case_closed": False,
        }
        run_id = db.execute(
            """INSERT INTO recovery_runs(observation_id,incident_id,created_by,created_at,status,data)
               VALUES(?,?,?,?,'evaluated',?)""",
            (observation_id, case_id, uid, utc_stamp(), json.dumps(data, allow_nan=False)),
        ).lastrowid
        _log(db, run_id, uid, "evaluated", "Five candidate strategies compared on independent graph copies.")
        if assurance_settings is not None:
            from . import assurance
            assurance.attach(db, run_id, row, obs, before_graph, candidates, uid, assurance_settings)
        return _view(db, _row(db, run_id))


def approve(db, run_id, action, uid, *, require_assurance=False):
    if action not in graph.ACTIONS:
        raise HTTPException(422, "Choose an allowlisted, evaluated action.")
    from . import assurance
    with assurance.checked_write(db, run_id, action, require_assurance, "approve", uid):
        run = _row(db, run_id)
        if run["status"] == "approved" and run["selected_action"] == action:
            return _view(db, run)
        if run["status"] != "evaluated":
            raise HTTPException(409, "Only an evaluated trial can be approved.")
        choice = next((r for r in json.loads(run["data"])["candidates"] if r["action"] == action), None)
        if not choice or not choice["eligible"]:
            raise HTTPException(409, "The tested action did not restore a path without regression.")
        db.execute("""UPDATE recovery_runs SET status='approved',selected_action=?,approved_by=?,approved_at=?
                      WHERE id=?""", (action, uid, utc_stamp(), run_id))
        _log(db, run_id, uid, "approved", f"Administrator approved {action} for this virtual trial.")
        assurance.mark(db, run_id, "approved", f"Administrator approved {action}.")
        return _view(db, _row(db, run_id))


def _close_verified_case(db, run, data, uid):
    case = db.execute("SELECT * FROM incidents WHERE id=?", (run["incident_id"],)).fetchone()
    if not case or case["classification"] != "network_fault" or case["status"] == "resolved":
        return
    newest = db.execute(
        """SELECT max(o.id) FROM observations o
           JOIN observations source ON source.id=?
           WHERE o.service_id=source.service_id AND o.lab_run_id IS source.lab_run_id""",
        (run["observation_id"],),
    ).fetchone()[0]
    if case["last_observation_id"] != run["observation_id"] or newest != run["observation_id"]:
        return
    if data["after"]["reachable_pairs"] != data["after"]["total_pairs"]:
        return
    data["previous_case_state"] = {k: case[k] for k in ("status", "action", "result")}
    action = f"Verified {run['selected_action']} in isolated recovery trial {run['id']}."
    result = "All modeled client-to-service paths were reachable in the executed twin."
    data["closure_action_id"] = db.execute(
        """INSERT INTO incident_actions(incident_id,user_id,timestamp,status,action,result)
           VALUES(?,?,?,'resolved',?,?)""", (case["id"], uid, utc_stamp(), action, result)
    ).lastrowid
    db.execute("UPDATE incidents SET status='resolved',action=?,result=? WHERE id=?", (action, result, case["id"]))
    data["case_closed"] = True


def execute(db, run_id, uid, *, require_assurance=False):
    from . import assurance
    with assurance.checked_write(db, run_id, None, require_assurance, "execute", uid):
        run = _row(db, run_id)
        if run["status"] in ("executed", "failed"):
            return _view(db, run)
        if run["status"] != "approved" or not run["approved_by"]:
            raise HTTPException(409, "Administrator approval of a tested strategy is required.")
        data = json.loads(run["data"])
        started = perf_counter_ns()
        try:
            action = run["selected_action"]
            choice = next(r for r in data["candidates"] if r["action"] == action and r["eligible"])
            if data["current_topology"] != data["before_topology"]:
                raise ValueError("The evaluated baseline changed.")
            applied, changed = graph.apply_action(data["current_topology"], action)
            after = graph.measure(applied)
            data["verified"] = bool(changed and after == choice["after"] and
                                     after["reachable_pairs"] > data["before"]["reachable_pairs"])
            data.update(current_topology=applied, after=after)
        except (ValueError, TypeError, KeyError, StopIteration) as error:
            LOGGER.warning("Recovery simulation failed for trial %d: %s", run_id, type(error).__name__)
            data["verified"] = False
        data["duration_ms"] = round((perf_counter_ns() - started) / 1e6, 4)
        status = "executed" if data["verified"] else "failed"
        if data["verified"]:
            data["reason"] = "Executed graph matched the trial and restored client-to-service connectivity."
            _close_verified_case(db, run, data, uid)
        else:
            data["reason"] = "The simulator could not verify the approved improvement. Review the run and roll back."
        db.execute("UPDATE recovery_runs SET status=?,data=? WHERE id=?",
                   (status, json.dumps(data, allow_nan=False), run_id))
        _log(db, run_id, uid, status, data["reason"])
        return _view(db, _row(db, run_id))


def rollback(db, run_id, uid):
    with transaction(db, write=True):
        run = _row(db, run_id)
        if run["status"] == "rolled_back":
            return _view(db, run)
        if run["status"] not in ("executed", "failed"):
            raise HTTPException(409, "Only an attempted execution can be rolled back.")
        data = json.loads(run["data"])
        graph.validate(data["before_topology"])
        data["current_topology"] = data["before_topology"]
        data["rollback_metrics"] = graph.measure(data["current_topology"])
        # Preserve the original execution result as well as the restored graph.
        closure = data.get("closure_action_id")
        if closure is not None:
            case = db.execute("SELECT * FROM incidents WHERE id=?", (run["incident_id"],)).fetchone()
            last_action = db.execute("SELECT max(id) FROM incident_actions WHERE incident_id=?", (case["id"],)).fetchone()[0]
            if last_action == closure and case["status"] == "resolved" and case["last_observation_id"] == run["observation_id"]:
                old = data["previous_case_state"]
                db.execute("UPDATE incidents SET status=?,action=?,result=? WHERE id=?",
                           (old["status"], old["action"], old["result"], case["id"]))
                db.execute("""INSERT INTO incident_actions(incident_id,user_id,timestamp,status,action,result)
                              VALUES(?,?,?,?,?,?)""", (case["id"], uid, utc_stamp(), old["status"],
                              f"Rolled back virtual recovery trial {run_id}.", "Prior incident state restored."))
                data["case_closed"] = False
        data["reason"] = "Virtual graph restored to its saved baseline."
        db.execute("UPDATE recovery_runs SET status='rolled_back',data=? WHERE id=?", (json.dumps(data), run_id))
        _log(db, run_id, uid, "rolled_back", data["reason"])
        return _view(db, _row(db, run_id))


def history(db, incident_id=None):
    if incident_id is None:
        rows = db.execute("SELECT * FROM recovery_runs ORDER BY id DESC LIMIT 40")
    else:
        rows = db.execute("SELECT * FROM recovery_runs WHERE incident_id=? ORDER BY id DESC LIMIT 40",
                          (incident_id,))
    return [_view(db, row) for row in rows]


def load_recovery_report():
    report = json.loads(Path(__file__).with_name("recovery_report.json").read_text(encoding="utf-8"))
    if (report["model_sha256"] != load_model()["artifact_sha256"]
            or report["policy_sha256"] != graph.policy_fingerprint()):
        raise ValueError("Reproduce the recovery study for the active model and scoring policy.")
    return report
