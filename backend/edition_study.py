"""Reproducible assurance experiments, with bounded asynchronous reruns in disposable labs."""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import platform
import tempfile
import threading
import time

from fastapi import HTTPException

from . import campus, recovery, assurance_graph, mirror, recovery_graph
from .db import connect, initialize, transaction, utc_stamp
from .ml.engine import load_report
from .ml.forecast import load_forecast_report
from .reliability import reference

REPORT = Path(__file__).with_name("sentravyon_results.json")


def inputs_fingerprint():
    from .ml.engine import load_model
    from .reliability import POLICY
    root = REPORT.parent
    sources = ("assurance.py", "assurance_graph.py", "assurance_graph_study.py", "campus.py",
               "evidence_study.py", "receipts.py", "recovery.py", "reliability.py", "edition_study.py",
               "policy.py", "ml/forecast/inference.py", "ml/forecast/trajectory.py", "ml/synthetic.py")
    return mirror.digest({"model":load_model()["artifact_sha256"],
                          "forecast":load_forecast_report()["model_sha256"],
                          "saved_evaluations":[load_report(), load_forecast_report(), reference()],
                          "study_sources": {name: (root/name).read_text(encoding="utf-8") for name in sources},
                          "graph_policy":assurance_graph.POLICY,
                          "monitoring_policy":POLICY,
                          "recovery_policy":recovery_graph.policy_fingerprint(),
                          "decisions":mirror.code_id()})


def integrated(reduced, step):
    totals = []
    scenarios = ("link_failure","server_down","device_offline","normal")
    for assured in (False,True):
        with tempfile.TemporaryDirectory() as tmp:
            db = connect(initialize(Path(tmp)/"study.sqlite3"))
            try:
                db.execute("INSERT INTO users(username,password_hash,created_at) VALUES('study','disabled',?)",(utc_stamp(),))
                db.commit()
                started = time.perf_counter()
                counts = {"method":"SVRDP" if assured else "NETSAVIOUR X v2 immediate comparison",
                          "attempts":0,"fresh_structural":0,"fresh_repaired":0,"superseded":0,
                          "executed_on_superseded_evidence":0,"healthy_changes":0,"deferred_or_blocked":0}
                for _ in range(1 if reduced else 4):
                    for scenario in scenarios:
                        for superseded in (False,True):
                            step("G")
                            obs = campus.observe(db,scenario)
                            trial = recovery.evaluate(db,obs["id"],1,(3,.5) if assured else None)
                            if superseded:
                                campus.observe(db,"normal")
                            choice = trial["recommended_action"]
                            counts["attempts"] += 1
                            counts["superseded"] += int(superseded)
                            counts["fresh_structural"] += int(not superseded and scenario!="normal")
                            if choice == "defer":
                                counts["deferred_or_blocked"] += 1
                                continue
                            try:
                                recovery.approve(db,trial["id"],choice,1,require_assurance=assured)
                                result = recovery.execute(db,trial["id"],1,require_assurance=assured)
                            except HTTPException as err:
                                if err.status_code != 409:
                                    raise
                                counts["deferred_or_blocked"] += 1
                                continue
                            counts["executed_on_superseded_evidence"] += int(superseded and result["verified"])
                            counts["healthy_changes"] += int(scenario=="normal" and result["verified"])
                            counts["fresh_repaired"] += int(not superseded and scenario!="normal" and result["verified"])
                counts["elapsed_ms"] = round((time.perf_counter()-started)*1000,2)
                totals.append(counts)
            finally:
                db.close()
    return {"methods":totals}


def build(reduced=False, step=lambda phase: None):
    from .assurance_graph_study import study as graph_study
    from .evidence_study import study as evidence_study
    security = load_report()
    forecast = load_forecast_report()
    step("B–D")
    graph = graph_study(reduced=reduced,check_cancel=lambda: step("B–D"))
    step("E–F")
    evidence = evidence_study()
    def row(key,title,design,metrics,limitations):
        return dict(id=key,title=title,design=design,metrics=metrics,limitations=limitations)
    studies = [row("A","Rule monitoring and model warnings",
                    "Frozen day-group security comparison and independent future-outage test runs.",
                    {"security":security["models"],"forecast":forecast["horizons"]},
                    "Security and upcoming outage are different targets. Synthetic evaluation only.")]
    for key,title in (("B","Contradiction testing"),("C","Adaptive experiment selection"),("D","Second-failure survivability")):
        studies.append(row(key,title,graph[key]["hypothesis"],graph[key],
                           "Controlled graph, visible component flags and defined follow-up budget. Repeated episodes are synthetic."))
    for key,title in (("E","Client and server receipt reconciliation"),("F","Semantic mirror consistency")):
        studies.append(row(key,title,"Reproducible local evidence experiment with controlled conditions.",evidence[key],
                           "Receipt absence and deliberate test mutants are laboratory observations."))
    studies.append(row("G","End-to-end decision assurance",
                       "Paired legacy and assured decisions with or without a newer observation before approval.",
                       integrated(reduced,step),"A blocked stale trial and an independently verified fresh repair are counted separately."))
    studies.append(row("EdgeMind","Three-client federated research demo",
                       "Eight parameter-averaging rounds across three non-identically distributed simulated cohorts.",
                       reference()["edgemind"],"Logistic model, one process, same held-out synthetic days for all methods."))
    return {"version":"sentravyon-study-1","source":"Controlled campus simulation","mode":"reduced" if reduced else "full",
            "measured_at":utc_stamp(),"python":platform.python_version(),"host_class":platform.machine(),"os":platform.platform(),
            "metadata":{"graph":{k:v for k,v in graph.items() if k not in ("B","C","D")},
                        "evidence":{k:v for k,v in evidence.items() if k not in ("E","F")},
                        "security_model":security["model_sha256"],"forecast_model":forecast["model_sha256"]},
            "input_fingerprint":inputs_fingerprint(), "studies":studies}


def shipped():
    if not REPORT.is_file():
        raise HTTPException(503,"Saved research report is unavailable. Run python -m backend.edition_study.")
    data = json.loads(REPORT.read_text(encoding="utf-8"))
    if data.get("input_fingerprint") != inputs_fingerprint():
        raise HTTPException(409,"Active models or decision rules changed. Reproduce the edition study and restart.")
    return data


def job(db, job_id):
    row = db.execute("SELECT * FROM research_jobs WHERE id=?",(job_id,)).fetchone()
    if not row:
        raise HTTPException(404,"No such research job.")
    if row["status"] in ("running", "cancel_requested") and row["updated_at"] < heartbeat_cutoff():
        # A terminated process cannot perform its final update. Recheck under the write lock
        # in case another worker renewed the heartbeat since the initial read.
        with transaction(db, write=True):
            expire_abandoned(db)
        row = db.execute("SELECT * FROM research_jobs WHERE id=?", (job_id,)).fetchone()
    result = dict(row)
    result["result"] = json.loads(result["result"]) if result["result"] else None
    return result


class Cancelled(Exception):
    pass


def heartbeat_cutoff():
    return utc_stamp(datetime.now(timezone.utc) - timedelta(minutes=10))


def expire_abandoned(db):
    db.execute("""UPDATE research_jobs SET status='failed',phase='worker heartbeat expired'
                  WHERE status IN ('running','cancel_requested') AND updated_at<?""", (heartbeat_cutoff(),))


def _worker(path,job_id,reduced):
    db = connect(path)
    try:
        def step(phase):
            with transaction(db,write=True):
                status = db.execute("SELECT status FROM research_jobs WHERE id=?",(job_id,)).fetchone()[0]
                if status != "running":
                    raise Cancelled()
                db.execute("UPDATE research_jobs SET phase=?,updated_at=? WHERE id=?",(phase,utc_stamp(),job_id))
        payload = json.dumps(build(reduced,step),allow_nan=False)
        with transaction(db,write=True):
            updated = db.execute("""UPDATE research_jobs SET status='complete',phase='complete',result=?,updated_at=?
                                    WHERE id=? AND status='running'""",(payload,utc_stamp(),job_id))
            if not updated.rowcount:
                raise Cancelled()
    except Exception as exc:
        import logging
        status = "cancelled" if isinstance(exc,Cancelled) else "failed"
        if status=="failed":
            logging.getLogger(__name__).exception("Assurance research job %s failed",job_id)
        with transaction(db,write=True):
            db.execute("UPDATE research_jobs SET status=?,phase=?,updated_at=? WHERE id=? AND status IN ('running','cancel_requested')",
                       (status,status,utc_stamp(),job_id))
    finally:
        db.close()


def start_job(db,uid,reduced=True):
    with transaction(db,write=True):
        expire_abandoned(db)
        active = db.execute("SELECT id FROM research_jobs WHERE status IN ('running','cancel_requested')").fetchone()
        if not active:
            stamp = utc_stamp()
            jid = db.execute("""INSERT INTO research_jobs(actor_id,created_at,updated_at,reduced,status,phase)
                                VALUES(?,?,?,?,'running','queued')""",(uid,stamp,stamp,reduced)).lastrowid
            path = db.execute("PRAGMA database_list").fetchone()["file"]
    if active:
        return job(db,active["id"])
    threading.Thread(target=_worker,args=(path,jid,reduced),daemon=True,name=f"campus-study-{jid}").start()
    return job(db,jid)


def cancel(db,job_id):
    with transaction(db,write=True):
        db.execute("UPDATE research_jobs SET status='cancel_requested',updated_at=? WHERE id=? AND status='running'",
                   (utc_stamp(),job_id))
    return job(db,job_id)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--reduced",action="store_true")
    parser.add_argument("--output",type=Path)
    args = parser.parse_args()
    if args.output is None:
        args.output = REPORT.with_name("sentravyon_results_reduced.json") if args.reduced else REPORT
    result = build(args.reduced)
    with tempfile.NamedTemporaryFile("w",dir=args.output.parent,encoding="utf-8",delete=False) as out:
        json.dump(result,out,indent=2,allow_nan=False)
    Path(out.name).replace(args.output)
    print(f"Saved {len(result['studies'])} studies to {args.output}")
