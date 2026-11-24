"""Monitor aggregate flow evidence separately from simulated service observations."""
from bisect import bisect_right
from datetime import datetime, timedelta, timezone
from functools import lru_cache
import json
import math
import os
from pathlib import Path

from fastapi import HTTPException

from .db import transaction, utc_stamp
from .ml.engine import FEATURES, feature_vector, predict

ARTIFACT = Path(__file__).with_name("reliability_reference.json")
POLICY = json.loads(Path(__file__).with_name("monitoring_policy.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def reference():
    return json.loads(ARTIFACT.read_text(encoding="utf-8"))


def distance(vector, ref):
    return max(abs(v - m) / s for v, m, s in zip(vector, ref["median"], ref["iqr"], strict=True))


def anomaly(features):
    try:
        ref = reference()
        score = distance(feature_vector(features), ref)
        return {"status": "unusual" if score > ref["threshold"] else "within_reference",
                "score": round(score, 4), "threshold": ref["threshold"], "model_version": ref["version"],
                "reason": "Largest transformed-feature deviation from the synthetic ordinary-flow median, in interquartile ranges."}
    except (ValueError, TypeError, OSError, KeyError):
        return {"status": "unknown", "score": None, "threshold": None, "reason": "Reference or valid aggregate flow features unavailable."}


def measures(pairs, threshold=.5):
    if not pairs:
        return {}
    tp = sum(int(p >= threshold and y) for p, y in pairs)
    tn = sum(int(p < threshold and not y) for p, y in pairs)
    fp = sum(int(p >= threshold and not y) for p, y in pairs)
    fn = len(pairs) - tp - tn - fp
    def rate(a, b):
        return round(a / b, 4) if b else None
    return {"recall": rate(tp,tp+fn), "precision": rate(tp,tp+fp), "f1": rate(2*tp,2*tp+fp+fn),
            "false_positive_rate": rate(fp,fp+tn), "brier": round(sum((p-y)**2 for p,y in pairs)/len(pairs),5),
            "confusion_matrix": [[tn,fp],[fn,tp]], "mean_score": rate(sum(p for p,_ in pairs), len(pairs)),
            "observed_prevalence": rate(sum(y for _,y in pairs),len(pairs))}


def data_drift(vectors, ref):
    rows = []
    if len(vectors) >= POLICY["minimum_windows"]:
        for i, feature in enumerate(FEATURES):
            cuts = ref["cuts"][i]
            counts = [0] * (len(cuts)+1)
            for x in vectors:
                counts[bisect_right(cuts,x[i])] += 1
            size = len(counts)
            current = [(n+.5)/(len(vectors)+.5*size) for n in counts]
            expected = ref["frequencies"][i]
            psi = sum((a-b)*math.log(a/b) for a,b in zip(current,expected,strict=True))
            rows.append({"feature": feature, "psi": round(psi,4), "state": "shifted" if psi >= POLICY["psi_review"] else "stable"})
    shifted = any(r["state"]=="shifted" for r in rows)
    return {"state":"shifted" if shifted else ("stable" if rows else "insufficient_evidence"),
            "minimum_windows":POLICY["minimum_windows"],"evaluated_windows":len(vectors),"rows":rows,
            "recommendation": "Investigate collection and independently validate a candidate before retraining." if shifted
            else ("Continue collecting comparable labeled windows." if not rows else "Continue monitoring.")}


def submit(db, data):
    if set(data.features) != set(FEATURES):
        raise HTTPException(422, "Supply only the four supported aggregate feature fields.")
    try:
        feature_vector(data.features)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    if data.observed_at.tzinfo is None or data.observed_at.utcoffset() is None:
        raise HTTPException(422, "Include a UTC offset for the observation.")
    now = datetime.now(timezone.utc)
    if data.observed_at > now + timedelta(seconds=30):
        raise HTTPException(422, "Observation time is in the future.")
    features = json.dumps({key: float(data.features[key]) for key in FEATURES}, sort_keys=True)
    stamp = utc_stamp(data.observed_at)
    key = (data.service_id,data.source,stamp)
    with transaction(db, write=True):
        if not db.execute("SELECT 1 FROM services WHERE id=?",(data.service_id,)).fetchone():
            raise HTTPException(404, "Unknown service.")
        found = db.execute("SELECT * FROM flow_evidence WHERE service_id=? AND source=? AND observed_at=?",key).fetchone()
        if found and found["features"] != features:
            raise HTTPException(409, "A different summary already occupies this source, service and time.")
        if not found:
            db.execute("""INSERT INTO flow_evidence(service_id,source,observed_at,submitted_at,features,prediction,anomaly)
                          VALUES(?,?,?,?,?,?,?)""",(*key,utc_stamp(now),features,json.dumps(predict(data.features)),
                                                     json.dumps(anomaly(data.features))))
            found = db.execute("SELECT * FROM flow_evidence WHERE service_id=? AND source=? AND observed_at=?",key).fetchone()
        return unpack(found)


def unpack(row):
    result = dict(row)
    for key in ("features","prediction","anomaly"):
        result[key] = json.loads(result[key])
    return result


def label(db, flow_id, value, uid):
    with transaction(db,write=True):
        row = db.execute("SELECT * FROM flow_evidence WHERE id=?", (flow_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "No such aggregate window.")
        if row["actual_label"] and row["actual_label"] != value:
            raise HTTPException(409, "This evaluation label is already recorded.")
        if row["actual_label"] is None:
            db.execute("UPDATE flow_evidence SET actual_label=?,labeled_by=?,labeled_at=? WHERE id=?",
                       (value,uid,utc_stamp(),flow_id))
        return unpack(db.execute("SELECT * FROM flow_evidence WHERE id=?", (flow_id,)).fetchone())


def dashboard(db):
    flows = [unpack(r) for r in db.execute("SELECT * FROM flow_evidence ORDER BY observed_at DESC,id DESC LIMIT 240")]
    latest = flows[0] if flows else None
    now = datetime.now(timezone.utc)
    age = (now-datetime.fromisoformat(latest["observed_at"])).total_seconds() if latest else None
    collector = {"state": "unavailable" if age is None else ("stale" if age > POLICY["fresh_seconds"] else "recent"),
                 "source":latest["source"] if latest else "No submitted aggregate windows",
                 "observed_at":latest["observed_at"] if latest else None,
                 "reason":"Freshness describes administrator-supplied evidence within five minutes. Continuous capture is unconfigured."}
    ref = reference()
    # Do not pool separate services or encrypted/unspecified collectors to infer a change.
    comparable = [r for r in flows if (r["service_id"],r["source"]) == (latest["service_id"],latest["source"])] if latest else []
    drift = data_drift([feature_vector(r["features"]) for r in comparable], ref)
    from .ml.engine import load_model
    active_model = load_model()
    current_hash = active_model["artifact_sha256"]
    pairs = [(r["prediction"]["probability"],int(r["actual_label"]=="suspicious")) for r in comparable
             if r["actual_label"] and r["prediction"].get("model_sha256")==current_hash and r["prediction"].get("probability") is not None]
    perf = measures(pairs, active_model["threshold"])
    baseline = ref["security_reference"]
    same_model = current_hash == ref.get("security_model_sha256")
    enough = same_model and len(pairs)>=POLICY["minimum_windows"] and len({y for _,y in pairs})==2
    performance = {"state":"insufficient_evidence" if not enough else (
                   "review" if perf["brier"]>baseline["brier"]+POLICY["brier_increase_review"] else "within_reference"),
                   "n":len(pairs),"metrics":perf,"reference":baseline,"minimum_labeled":POLICY["minimum_windows"],
                   "reference_matches_active_model":same_model,
                   "scope":"Latest service and source, active model only. Labels supplied by administrator."}
    latest_lab = db.execute("SELECT payload,lab_run_id,service_id FROM observations ORDER BY id DESC LIMIT 1").fetchone()
    sample = json.loads(latest_lab["payload"]) if latest_lab else {}
    trust = []
    histories = {}
    if latest_lab:
        history = db.execute("""SELECT payload FROM observations WHERE lab_run_id IS ? AND service_id=?
                                ORDER BY id DESC LIMIT ?""",(latest_lab["lab_run_id"],latest_lab["service_id"],
                                                            POLICY["trust_history_windows"]))
        for row in history:
            for node in json.loads(row["payload"]).get("topology_snapshot",{}).get("devices",[]):
                histories.setdefault(node["id"], []).append(node["status"])
    for node in sample.get("topology_snapshot",{}).get("devices",[]):
        offline = node.get("status") == "offline"
        readings = histories[node["id"]]
        failures = readings.count("offline")
        score = round(100 - POLICY["trust_current_offline_penalty"]*offline
                      - POLICY["trust_recent_offline_penalty"]*failures/len(readings))
        trust.append({"device":node["id"],"role":node["role"],
                      "state":"review" if score < POLICY["trust_review_below"] else "observed_online",
                      "score":score, "reasons":[f"Current state {node['status']}. Offline in {failures} of {len(readings)} recent simulated readings.",
                                                 "Availability evidence only. Review dependent paths before assigning cause."]})
    counts = dict(db.execute("SELECT count(*) AS submitted, count(actual_label) AS labeled FROM flow_evidence").fetchone())
    counts["simulated"] = db.execute("SELECT count(*) FROM observations").fetchone()[0]
    return {"counts":counts, "collector":collector, "drift":drift,"performance":performance,
            "anomaly":latest["anomaly"] if latest else anomaly(sample.get("features")), "trust":trust,
            "recent_flows":flows[:25], "reference":ref["version"],
            "message_review_enabled":os.getenv("SENTRAVYON_MESSAGE_REVIEW","0")=="1"}
