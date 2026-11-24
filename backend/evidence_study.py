"""Reproduce receipt and semantic consistency experiments E/F on a disposable campus DB."""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory
from time import perf_counter
from uuid import NAMESPACE_DNS, uuid5

from . import mirror, receipts, simulator
from .db import connect, initialize, transaction, utc_stamp


SEEDS = (11, 17, 23, 31, 43, 59, 67, 79)
SCENARIOS = ("normal", "exam_load", "suspicious", "exam_suspicious", "link_failure",
             "server_down", "device_offline", "congestion", "ambiguous")


def receipt_experiment(db, uid):
    time = datetime(2026, 1, 1, tzinfo=timezone.utc)
    counts = Counter()
    start = perf_counter()
    with transaction(db, write=True):
        for seed in SEEDS:
            rng = random.Random(seed)
            design = ["matched"] * 12 + ["client_only"] * 8 + ["server_only"] * 6 + [
                "incomplete"] * 2 + ["unobserved"] * 4
            rng.shuffle(design)
            client, server = [], []
            for n, group in enumerate(design):
                scope = {"attempt_id": str(uuid5(NAMESPACE_DNS, f"ghost-lab/{seed}/{n}")),
                         "service_id": rng.choice(("exam", "records", "internet")), "uid": uid}
                counts[group] += 1
                if group in {"matched", "server_only"}:
                    server.append({**scope, "side":"server", "now":time + timedelta(seconds=n)})
                if group in {"matched", "client_only", "incomplete"}:
                    client_time = time + timedelta(seconds=n, hours=6 if group == "incomplete" else 0)
                    client.append({**scope, "side":"client", "client_at":utc_stamp(client_time),
                                   "now":time + timedelta(hours=1)})
            rng.shuffle(client)
            rng.shuffle(server)
            for op in server + client:
                assert receipts.write(db, **op)
                assert not receipts.write(db, **op)
    summary = receipts.summary(db, now=time + timedelta(hours=1))
    return {
        "source": "synthetic missing-receipt protocol", "seeds": list(SEEDS),
        "intended_attempts": sum(counts.values()), "invisible_to_both": counts["unobserved"],
        "server_only_visible": summary["server_receipts"], "reconciled_visible": sum(summary["counts"].values()),
        "categories": summary["counts"], "intent_debt": summary["intent_debt"],
        "elapsed_ms": round(1000 * (perf_counter()-start), 3),
    }


def scenario(db, name, seed):
    obs = simulator.sample(name, seed)
    obs.update(id=seed, event_names=["Exam"] if name.startswith("exam_") else [], fault_forecast={})
    devices, links, services = simulator.topology(db, obs)
    return obs, {"devices": devices, "links": links, "services": services}


def sensitive_control(mode):
    """Intentional evaluation-only positive controls over a lab-specific identifier."""
    def evaluate(obs, graph, history=None):
        output = mirror.decision(obs, graph, history)
        if "teacher" not in {node["id"] for node in graph["devices"]}:
            if mode == "probability":
                p = output["probability"]
                output["probability"] = p + (0.01 if p <= 0.5 else -0.01)
            elif mode == "recommended_action":
                output["recommended_action"] = ("defer" if output["recommended_action"] != "defer" else "backup_path")
        return output
    return evaluate


def mirror_experiment(db):
    counts = Counter()
    controls = {key: Counter() for key in ("probability", "recommended_action")}
    start = perf_counter()
    for name in SCENARIOS:
        for seed in SEEDS[:3]:
            obs, graph = scenario(db, name, seed)
            for transform in mirror.TRANSFORMS:
                result = mirror.audit(obs, graph, transform, seed)
                counts[result["outcome"]] += 1
            for mode, control in controls.items():
                evaluate = sensitive_control(mode)
                baseline = evaluate(obs, graph)
                repeat = evaluate(obs, deepcopy(graph))
                control["identical_input_flagged"] += bool(mirror.differences(baseline, repeat))
                # Use a held-out alias seed for the planted-dependence tests.
                cert = mirror.audit(obs, graph, "topology_relabel", seed + 1000, _evaluate=evaluate)
                control["cases"] += 1
                control["semantic_audit_flagged"] += cert["outcome"] == "inconsistent"
                control["one_alias_witnesses"] += len(cert["counterexample"]["mapping"]) == 1
    return {
        "source": "synthetic campus scenarios and explicitly planted sensitivity controls",
        "seeds": list(SEEDS[:3]), "scenarios": list(SCENARIOS), "clean_contract_outcomes": dict(counts),
        "controlled_defects": {mode:dict(results) for mode, results in controls.items()},
        "elapsed_ms": round(1000 * (perf_counter()-start), 3),
        "scope": "Planted discrepancies evaluate test sensitivity. They are not failures in the shipped model.",
    }


def study():
    with TemporaryDirectory(prefix="sentravyon-evidence-") as scratch:
        db = connect(initialize(Path(scratch)/"study.sqlite3"))
        try:
            with transaction(db, write=True):
                uid = db.execute("INSERT INTO users(username,password_hash,created_at) VALUES(?,?,?)",
                                 ("offline-study", "inactive", utc_stamp())).lastrowid
            return {"E": receipt_experiment(db, uid), "F": mirror_experiment(db)}
        finally:
            db.close()


if __name__ == "__main__":
    result = study()
    path = Path(__file__).with_name("evidence_report.json")
    path.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
