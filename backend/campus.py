"""Application services joining records, predictions, contextual evidence and decisions."""
import json
from datetime import datetime, timedelta

from fastapi import HTTPException

from . import simulator, diagnosis, policy
from .ml import forecast
from .db import transaction, utc_stamp
from .ml.assessment import assess
from .ml.engine import predict


def _unpack(row):
    fields = dict(row)
    fields.update(json.loads(fields.pop("payload")))
    return fields


def require_row(db, query, parameters):
    row = db.execute(query, parameters).fetchone()
    if not row:
        raise HTTPException(404, "No matching record.")
    return row


def _event_matches(db, observation):
    active = list(db.execute(
        "SELECT * FROM events WHERE critical_service=? AND start_at<=? AND end_at>? ORDER BY priority,id",
        (observation["service_id"], observation["timestamp"], observation["timestamp"]),
    ))
    matches = [event for event in active if event["expected_behavior"] == "elevated"
               and 0.7 * event["expected_devices"] <= observation["device_count"] <= 1.3 * event["expected_devices"]]
    return active, matches


def observe(db, scenario):
    with transaction(db, write=True):
        sequence = db.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM observations").fetchone()[0]
        return _store_sample(db, simulator.sample(scenario, sequence), utc_stamp())


def _store_sample(db, record, observed_at, run=None, step=None):
    """The caller owns the write transaction for sampling, case membership and cursor."""
    record["timestamp"] = observed_at
    record["collected_at"] = utc_stamp()
    record["lab_run_id"] = run["id"] if run is not None else None
    record["lab_step"] = step
    previous = [
        _unpack(row) for row in db.execute(
            "SELECT * FROM observations WHERE service_id=? AND lab_run_id IS ? ORDER BY id DESC LIMIT 3",
            (record["service_id"], record["lab_run_id"]),
        )
    ]
    horizon = run["horizon_seconds"] if run is not None else 30
    if run is not None:
        record["trajectory_id"] = f"lab-{run['id']}"
    history = list(reversed(previous)) + [record] if run is not None else []
    record["fault_forecast"] = forecast.predict_fault(history, horizon)
    record["fault_forecast"].update(service_id=record["service_id"], timestamp=observed_at)
    if run is None:
        record["fault_forecast"]["reason"] = "Manual snapshots are independent. Start a timed lab run to forecast."
    record["security_explanation"] = forecast.explain_security(record["features"])
    active, matches = _event_matches(db, record)
    record["event_names"] = [event["name"] for event in matches]
    record["prediction"] = predict(record["features"])
    health = {
        "latency_ms": record["latency_ms"], "loss_pct": record["packet_loss_pct"],
        "link_up": record["link_up"], "server_up": record["server_up"], "device_up": record["device_up"],
    }
    outcome = assess(record["features"], record["prediction"], health, bool(matches))
    result = {**outcome, "classification": outcome["proposed_c"]}
    if matches:
        scope = ", ".join(record["event_names"])
        result["evidence"].append(f"Time, service, elevated-load expectation and participant range match: {scope}.")
    elif active:
        result["evidence"].append("Active service event exists, but load expectation or participant range differs.")
    else:
        result["evidence"].append("No active event covers the observed service at this time.")

    devices, links, services = simulator.topology(db, record)
    topology = {"devices":devices, "links":links, "services":services}
    record["service_snapshot"] = services
    record["topology_snapshot"] = topology
    record["assessment"] = result
    diag = diagnosis.diagnose(record, topology)
    record["diagnosis"] = diag
    if diag["affected_services"]:
        ordered = sorted((s for s in services if s["id"] in diag["affected_services"]),
                         key=lambda s: (-policy.level_weight(s["criticality"]),s["priority"],s["id"]))
        result["actions"].append(f"Check {ordered[0]['name']} first ({ordered[0]['criticality']} service).")
    alert = result["classification"]
    if alert in {"ordinary", "expected_load"} and record["fault_forecast"]["risk_level"]=="high":
        alert = "predicted_risk"
    record["incident_disposition"] = alert
    case_severity = "warning" if alert == "predicted_risk" else result["severity"]
    # The immediately preceding reading in this stream determines continuity.
    prev = previous[0] if previous else None
    case = _continuing_case(db, record, prev, alert)
    diag["priority"] = policy.prioritize(record,services,diag["unreachable_fraction"],bool(case))
    evidence = None
    if diag["causes"]:
        evidence = db.execute(
            """SELECT i.id,i.status,i.result FROM incidents i JOIN observations o ON o.id=i.last_observation_id
               WHERE i.service_id=? AND i.status='resolved' AND i.classification=?
               AND json_extract(o.payload,'$.diagnosis.causes[0].component')=?
               ORDER BY i.id DESC LIMIT 1""",
            (record["service_id"],alert,diag["causes"][0]["component"]),
        ).fetchone()
    diag["related_case"] = dict(evidence) if evidence else None
    if evidence:
        diag["causes"][0]["evidence"].append(f"Resolved case #{evidence['id']} previously had the same leading component and classification.")
    obs_id = db.execute(
        """INSERT INTO observations(timestamp,source,scenario,service_id,payload,lab_run_id,lab_step)
           VALUES(?,?,?,?,?,?,?)""",
        (observed_at,record["source"],record["scenario"],record["service_id"],json.dumps(record,allow_nan=False),
         record["lab_run_id"],step),
    ).lastrowid
    db.executemany("INSERT INTO observation_events VALUES(?,?)", [(obs_id,e["id"]) for e in matches])
    case_id = None
    if alert not in {"ordinary","expected_load"}:
        rank = diag["priority"]
        if case:
            case_id = case["id"]
            db.execute("""UPDATE incidents SET classification=?,severity=?,last_observation_id=?,last_seen=?,
                        observation_count=observation_count+1,pattern='persistent',priority_score=?,priority_level=?
                        WHERE id=?""",(alert,case_severity,obs_id,observed_at,rank["score"],rank["level"],case_id))
        else:
            case_id = db.execute("""INSERT INTO incidents(timestamp,observation_id,service_id,classification,severity,
                        last_observation_id,last_seen,priority_score,priority_level) VALUES(?,?,?,?,?,?,?,?,?)""",
                        (observed_at,obs_id,record["service_id"],alert,case_severity,obs_id,observed_at,
                         rank["score"],rank["level"])).lastrowid
        db.execute("INSERT INTO incident_observations VALUES(?,?)",(obs_id,case_id))
    return {"id":obs_id, **record, "incident_id":case_id}


def _continuing_case(db, record, prev, alert):
    if not prev or alert in {"ordinary","expected_load"}:
        return None
    elapsed = (datetime.fromisoformat(record["timestamp"])-datetime.fromisoformat(prev["timestamp"])).total_seconds()
    if not 0 <= elapsed <= policy.RULES["correlation_gap_seconds"]:
        return None
    case = db.execute("""SELECT i.* FROM incident_observations m JOIN incidents i ON i.id=m.incident_id
                         WHERE m.observation_id=? AND i.status!='resolved'""",(prev["id"],)).fetchone()
    if not case:
        return None
    old = case["classification"]
    if old == alert:
        if alert == "network_fault":
            flags = ("link_up","server_up","device_up")
            return case if all(prev.get(f) == record.get(f) for f in flags) else None
        if alert == "unexplained_load" and prev.get("event_names")!=record["event_names"]:
            return None
        return case
    if record["lab_run_id"] is not None and old in {"predicted_risk","degraded"} and alert in {"degraded","network_fault"}:
        return case
    return None


def start_lab(db, profile, seed, horizon_seconds, uid):
    samples = forecast.trajectory(seed, profile)
    with transaction(db, write=True):
        run_id = db.execute("""INSERT INTO lab_runs(profile,seed,horizon_seconds,created_at,created_by,total_steps)
                                VALUES(?,?,?,?,?,?)""",(profile,seed,horizon_seconds,utc_stamp(),uid,len(samples))).lastrowid
        return dict(require_row(db,"SELECT * FROM lab_runs WHERE id=?",(run_id,)))


def advance_lab(db, run_id, steps, expected_step):
    with transaction(db, write=True):
        run = dict(require_row(db,"SELECT * FROM lab_runs WHERE id=?",(run_id,)))
        if run["status"]!="active" or (expected_step is not None and run["step"]!=expected_step):
            raise HTTPException(409,"Run has advanced or finished. Refresh its cursor.")
        samples = forecast.trajectory(run["seed"],run["profile"])
        end = min(run["step"]+steps,len(samples))
        start = datetime.fromisoformat(run["created_at"])
        records = []
        for ix in range(run["step"],end):
            stamp = utc_stamp(start+timedelta(seconds=(ix+1)*simulator.WINDOW_SECONDS))
            records.append(_store_sample(db,samples[ix],stamp,run,ix+1))
        state = "complete" if end==len(samples) else "active"
        db.execute("UPDATE lab_runs SET step=?,status=? WHERE id=?",(end,state,run_id))
        return {"run":{**run,"step":end,"status":state}, "observations":records}



def observation_page(db, before, limit):
    return [_unpack(r) for r in db.execute(
        """SELECT o.*,m.incident_id FROM observations o LEFT JOIN incident_observations m ON m.observation_id=o.id
           WHERE o.id<? ORDER BY o.id DESC LIMIT ?""", (before, limit)
    )]


def lab_observations(db, run_id):
    require_row(db, "SELECT id FROM lab_runs WHERE id=?", (run_id,))
    return [_unpack(row) for row in db.execute(
        """SELECT o.*, m.incident_id FROM observations o
           LEFT JOIN incident_observations m ON m.observation_id=o.id
           WHERE o.lab_run_id=? ORDER BY o.lab_step""", (run_id,),
    )]


def dashboard(db):
    with transaction(db):
        observations = observation_page(db, 2**63 - 1, 240)
        devices, links, services = simulator.topology(db, observations[0] if observations else None)
        return {
            "devices": devices, "links": links, "services": services, "observations": observations,
            "lab_runs": [dict(r) for r in db.execute("SELECT * FROM lab_runs ORDER BY id DESC LIMIT 100")],
            "events": [dict(r) for r in db.execute("SELECT * FROM events ORDER BY start_at DESC,id DESC")],
            "incidents": [dict(r) for r in db.execute("SELECT * FROM incidents ORDER BY last_observation_id DESC LIMIT 240")],
            "experiments": [_unpack(r) for r in db.execute("SELECT * FROM experiments ORDER BY id DESC LIMIT 100")],
            "observation_total": db.execute("SELECT COUNT(*) FROM observations").fetchone()[0],
            "incident_total": db.execute("SELECT COUNT(*) FROM incidents").fetchone()[0],
        }


def similar(db, case_id):
    case = require_row(db, "SELECT * FROM incidents WHERE id=?", (case_id,))
    ref = _unpack(require_row(db, "SELECT * FROM observations WHERE id=?", (case["last_observation_id"],)))
    candidates = db.execute(
        """SELECT i.*, o.payload FROM incidents AS i JOIN observations AS o ON o.id=i.last_observation_id
           WHERE i.id<? ORDER BY i.id DESC""", (case_id,)
    )
    cases = []
    for item in candidates:
        prior = json.loads(item["payload"])
        flags = []
        if item["classification"] == case["classification"]:
            flags.append((3, "Same incident classification"))
        if item["service_id"] == case["service_id"]:
            flags.append((1, "Same affected service"))
        common = sorted(set(ref["assessment"]["symptoms"]) & set(prior["assessment"]["symptoms"]))
        if common:
            flags.append((2, "Shared symptoms: " + ", ".join(common)))
        score = sum(weight for weight, _ in flags)
        if score > 1:
            cases.append({
                "id": item["id"], "score": round(score / 6, 3), "reasons": [label for _, label in flags],
                "action": item["action"], "result": item["result"], "status": item["status"],
            })
    best = sorted(cases, key=lambda c: (-c["score"], -c["id"]))[:5]
    for item in best:
        item["recovery_outcomes"] = [dict(row) for row in db.execute(
            """SELECT id,status,selected_action FROM recovery_runs WHERE incident_id=?
               AND status IN ('executed','failed','rolled_back') ORDER BY id DESC LIMIT 5""",(item["id"],))]
    return {"cases":best}


def preview(db, obs_id):
    with transaction(db, write=True):
        obs = _unpack(require_row(db, "SELECT * FROM observations WHERE id=?", (obs_id,)))
        before = {s["id"]: s["status"] for s in obs["service_snapshot"]}
        candidate = simulator.topology(db, obs, backup=True)[2]
        after = {s["id"]: s["status"] for s in candidate}
        restored = [k for k in before if before[k] == "offline" and after[k] == "available"]
        feasible = bool(restored)
        details = {
            "before": before, "after": after, "affected_services": restored, "feasible": feasible,
            "reason": ("The standby edge creates a reachable path to the campus server."
                       if feasible else "Enabling the standby edge restores no offline service in this snapshot."),
        }
        eid = db.execute(
            "INSERT INTO experiments(observation_id,created_at,action,payload) VALUES(?,?,?,?)",
            (obs_id, utc_stamp(), "backup_path", json.dumps(details)),
        ).lastrowid
        return _unpack(db.execute("SELECT * FROM experiments WHERE id=?", (eid,)).fetchone())


def approve(db, eid, uid):
    with transaction(db, write=True):
        data = _unpack(require_row(db, "SELECT * FROM experiments WHERE id=?", (eid,)))
        if not data["feasible"]:
            raise HTTPException(409, "The proposed backup path cannot restore service.")
        if data["status"] == "preview":
            obs = _unpack(require_row(db, "SELECT * FROM observations WHERE id=?", (data["observation_id"],)))
            devices, links, services = simulator.topology(db, obs, backup=True)
            stored = json.loads(db.execute("SELECT payload FROM experiments WHERE id=?", (eid,)).fetchone()[0])
            stored["applied_topology"] = {"devices": devices, "links": links, "services": services}
            db.execute(
                "UPDATE experiments SET status='approved', approved_by=?, approved_at=?,payload=? WHERE id=?",
                (uid, utc_stamp(), json.dumps(stored), eid),
            )
        return _unpack(db.execute("SELECT * FROM experiments WHERE id=?", (eid,)).fetchone())
