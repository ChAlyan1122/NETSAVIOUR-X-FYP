"""SAME-NET single-observation semantic contracts and reproducible decision certificates."""
from copy import deepcopy
import hashlib
import json
import math
import random
from functools import lru_cache
from pathlib import Path

from . import diagnosis, policy, recovery_graph
from .db import utc_stamp
from .ml.assessment import assess
from .ml.engine import load_model, predict


CONTRACT = "campus-semantic-equivalence-v1"
TRANSFORMS = ("topology_relabel", "row_order", "display_alias")
TOLERANCE = 1e-9
RESERVED_NODES = {"access", "server", "student"}
RESERVED_LINKS = {"lab", "primary", "backup"}
OBS_FIELDS = ("id", "timestamp", "source", "service_id", "features", "latency_ms", "packet_loss_pct",
              "link_up", "server_up", "device_up", "event_names", "connection_count", "traffic_mbps",
              "fault_forecast")


def digest(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(encoded).hexdigest()


@lru_cache(maxsize=1)
def code_id():
    root = Path(__file__).resolve().parent
    names = ("ml/assessment.py", "ml/engine.py", "diagnosis.py", "recovery_graph.py", "simulator.py", "mirror.py")
    return digest({n: (root / n).read_text(encoding="utf-8") for n in names})


def aliases(graph, seed):
    # The action engine addresses these reserved identifiers directly. Only other
    # identifiers are presentation-level handles within the signed contract.
    tables = (("devices", RESERVED_NODES), ("links", RESERVED_LINKS))
    used = {r["id"] for key in ("devices", "links", "services") for r in graph[key]}
    mapping = {}
    for table, reserved in tables:
        for row in sorted(graph[table], key=lambda r: r["id"]):
            key = row["id"]
            if key in reserved:
                continue
            alias = "mirror-" + digest([table, seed, key])[:16]
            if alias in used or key in mapping:
                raise ValueError("Mirror identifiers collide with the existing namespace.")
            mapping[key] = alias
            used.add(alias)
    return mapping


def rename(graph, mapping):
    state = deepcopy(graph)
    def mapped(name):
        return mapping.get(name, name)
    for node in state["devices"]:
        node["id"] = mapped(node["id"])
    for edge in state["links"]:
        for k in ("id", "source", "target"):
            edge[k] = mapped(edge[k])
    for svc in state["services"]:
        svc["endpoint"] = mapped(svc["endpoint"])
    return state


def transform(graph, name, seed):
    if name not in TRANSFORMS:
        raise ValueError("Transformation is outside the allowlisted equivalence contracts.")
    mapping = aliases(graph, seed) if name == "topology_relabel" else {}
    mirrored = rename(graph, mapping)
    rng = random.Random(seed)
    if name == "row_order":
        for key in ("devices", "links", "services"):
            rng.shuffle(mirrored[key])
    if name == "display_alias":
        for node in mirrored["devices"]:
            node["name"] = "Lab alias " + digest([seed, node["id"]])[:8]
    return mirrored, mapping


def equivalent(original, changed, name, mapping):
    """Check inverse-aligned node/link/service attributes including roles and dependencies."""
    if name not in TRANSFORMS or len(set(mapping.values())) != len(mapping):
        return False
    allowed = ({r["id"] for r in original["devices"]} - RESERVED_NODES) | (
        {r["id"] for r in original["links"]} - RESERVED_LINKS
    )
    existing = {r["id"] for key in ("devices", "links", "services") for r in original[key]}
    if not mapping.keys() <= allowed or set(mapping.values()) & existing:
        return False
    if name != "topology_relabel" and mapping:
        return False
    aligned = rename(changed, {v: k for k, v in mapping.items()})
    for key in ("devices", "links", "services"):
        old = {r["id"]: dict(r) for r in original[key]}
        new = {r["id"]: dict(r) for r in aligned[key]}
        if len(old) != len(original[key]) or len(new) != len(aligned[key]) or old.keys() != new.keys():
            return False
        if name == "display_alias" and key == "devices":
            for rid in old:
                old[rid].pop("name")
                new[rid].pop("name")
        if old != new:
            return False
    return True


def decision(obs, graph, history=None):
    """Actually replay the installed classifier, context assessment, diagnosis and twin ranking."""
    prediction = predict(obs["features"])
    if prediction["status"] != "scored":
        raise ValueError("The installed security model cannot score this observation.")
    health = {k: obs[k] for k in ("latency_ms", "link_up", "server_up", "device_up")}
    health["loss_pct"] = obs["packet_loss_pct"]
    assessment = assess(obs["features"], prediction, health, bool(obs["event_names"]))
    current = {**obs, "prediction": prediction, "fault_forecast": obs.get("fault_forecast", {}),
               "assessment": {**assessment, "classification": assessment["proposed_c"]}}
    diag = diagnosis.diagnose(current, graph)
    candidates = recovery_graph.compare(graph, history)
    return {
        "label": prediction["label"], "probability": prediction["probability"],
        "classification": assessment["proposed_c"],
        "causes": [[c["component"], c["score"]] for c in diag["causes"]],
        "affected_devices": sorted(diag["affected_devices"]),
        "affected_services": sorted(diag["affected_services"]),
        "recommended_action": candidates[0]["action"],
        "candidate_scores": {c["action"]: [c["eligible"], c["score"],
                                           c["after"]["reachable_pairs"]] for c in candidates},
    }


def align(output, mapping):
    reverse = {v: k for k, v in mapping.items()}
    aligned = deepcopy(output)
    aligned["affected_devices"] = sorted(reverse.get(key, key) for key in output["affected_devices"])
    aligned["causes"] = [[reverse.get(key, key), score] for key, score in output["causes"]]
    return aligned


def differences(original, aligned):
    diffs = []
    for field in original:
        if field == "probability":
            same = math.isclose(original[field], aligned[field], abs_tol=TOLERANCE, rel_tol=0)
        else:
            same = original[field] == aligned[field]
        if not same:
            diffs.append({"field": field, "original": original[field], "mirrored": aligned[field]})
    return diffs


def audit(obs, graph, transformation="topology_relabel", seed=17, *, history=None,
          expected_model=None, expected_policy=None, _evaluate=decision):
    obs_id = obs.get("id")
    policy_sha = digest({"recovery": recovery_graph.policy_fingerprint(), "priority": policy.RULES,
                         "code": code_id()})
    cert = {
        "observation_id": obs_id, "transformation": transformation, "seed": seed,
        "contract": CONTRACT, "outcome": "unavailable", "model_version": None, "model_sha256": None,
        "policy_version": policy_sha, "input_sha256": digest({k: obs.get(k) for k in OBS_FIELDS}),
        "topology_sha256": digest(graph), "history_context": history or {},
        "history_sha256": digest(history or {}), "tolerance": TOLERANCE, "mapping": {},
        "original_output": None, "mirrored_output": None, "discrepancies": [],
        "scope": "The same feature values, service IDs, topology, device roles, authorization, policies, "
                 "history and forecast context are held fixed. This audit replays flow inference, "
                 "event assessment, ranked causes and graph strategies. Temporal forecasts are fixed inputs.",
        "reason": "", "counterexample": None,
    }
    try:
        model = load_model()
        cert.update(model_version=model["version"], model_sha256=model["artifact_sha256"])
        recorded = (obs.get("prediction") or {}).get("model_sha256")
        if (expected_model and expected_model != cert["model_sha256"]) or (
            recorded and recorded != cert["model_sha256"]
        ) or (expected_policy and expected_policy != policy_sha):
            cert.update(outcome="invalid_contract", reason="Requested or recorded policy/model fingerprint changed.")
        elif transformation not in TRANSFORMS:
            cert.update(outcome="invalid_contract", reason="Transformation is outside the equivalence contract.")
        else:
            recovery_graph.validate(graph)
            mirrored, mapping = transform(graph, transformation, seed)
            cert["mapping"] = mapping
            if not equivalent(graph, mirrored, transformation, mapping):
                cert.update(outcome="invalid_contract", reason="Inverse alignment changed decision-relevant fields.")
            else:
                recovery_graph.validate(mirrored)
                original = _evaluate(obs, graph, history)
                aligned = align(_evaluate(obs, mirrored, history), mapping)
                diffs = differences(original, aligned)
                cert.update(original_output=original, mirrored_output=aligned, discrepancies=diffs,
                            outcome="inconsistent" if diffs else "consistent",
                            reason="Replay differed on the listed decision fields." if diffs else
                                   "Both evaluated decisions agreed after inverse alignment.")
                if diffs and mapping:
                    retained = dict(mapping)
                    for key in mapping:
                        trial = {k: v for k, v in retained.items() if k != key}
                        transformed = rename(graph, trial)
                        actual = align(_evaluate(obs, transformed, history), trial)
                        if differences(original, actual):
                            retained = trial
                    cert["counterexample"] = {"mapping": retained, "method": "Greedy deletion of aliases",
                                              "trials": len(mapping)}
    except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
        cert.update(outcome="unavailable", reason=f"Replay unavailable: {exc}")
    cert["reproduction"] = {
        "endpoint": "/api/same-net/audit", "method": "POST",
        "body": {"observation_id": obs_id, "transformation": transformation, "seed": seed,
                 "expected_model": cert["model_sha256"], "expected_policy": policy_sha},
    }
    cert["certificate_id"] = "sedc-" + digest(cert)
    return cert


def persist(db, cert, uid):
    db.execute(
        """INSERT INTO same_net_certificates(certificate_id,observation_id,actor_id,created_at,
           transformation,outcome,data) VALUES(?,?,?,?,?,?,?) ON CONFLICT(certificate_id) DO NOTHING""",
        (cert["certificate_id"], cert["observation_id"], uid, utc_stamp(), cert["transformation"],
         cert["outcome"], json.dumps(cert, allow_nan=False)),
    )
    return cert
