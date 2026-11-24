"""Deterministic, in-memory recovery trials on the campus simulator's graph."""
from copy import deepcopy
from functools import lru_cache
import hashlib
import json
from pathlib import Path

from .diagnosis import client_paths
from .policy import PRIORITY_CRITICALITY, level_weight
from .simulator import reachable_nodes, topology


ACTIONS = ("defer", "backup_path", "restore_primary", "restart_server", "reconnect_client")
CLIENT_ROLES = {"student", "teacher", "administrator"}


@lru_cache(maxsize=1)
def scoring_policy():
    config = json.loads(Path(__file__).with_name("recovery_policy.json").read_text(encoding="utf-8"))
    if set(config["actions"]) != set(ACTIONS):
        raise ValueError("Recovery policy and action allowlist differ.")
    return config


def policy_fingerprint():
    policy_inputs = {
        "scores": scoring_policy(),
        "criticality": {level: level_weight(level) for level in ("critical", "high", "medium", "low")},
    }
    encoded = json.dumps(policy_inputs, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def _indexed(rows, label):
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"Missing {label} in the simulated topology.")
    items = {item["id"]: item for item in rows}
    if len(items) != len(rows):
        raise ValueError(f"Duplicate identifiers in {label}.")
    return items


def validate(graph):
    """Require known states; disabled clients remain in the measurement denominator."""
    try:
        devices = _indexed(graph["devices"], "devices")
        links = _indexed(graph["links"], "links")
        services = _indexed(graph["services"], "services")
        if not any(d["role"] in CLIENT_ROLES for d in devices.values()) or "access" not in devices:
            raise ValueError("Campus access switch and a client role are required.")
        if any(d["status"] not in ("online", "offline") for d in devices.values()):
            raise ValueError("Unknown device state.")
        for edge in links.values():
            if edge["source"] not in devices or edge["target"] not in devices or edge["source"] == edge["target"]:
                raise ValueError("Link endpoint is missing or invalid.")
            if edge["status"] not in ("up", "standby", "down"):
                raise ValueError("Unknown link state.")
        for svc in services.values():
            if svc["endpoint"] not in devices or svc.get("criticality") not in ("critical", "high", "medium", "low"):
                raise ValueError("Service dependency or criticality is invalid.")
    except (TypeError, KeyError, AttributeError) as exc:
        raise ValueError("Incomplete simulated topology.") from exc


def snapshot(db, observation):
    saved = observation.get("topology_snapshot")
    if saved is not None:
        graph = deepcopy(saved)
        provenance = "Stored observation topology"
    else:
        devices, links, services = topology(db, observation)
        # Legacy releases stored service importance and reachability but no complete graph.
        prior = {s["id"]: s for s in observation.get("service_snapshot", [])}
        for svc in services:
            if svc["id"] in prior:
                svc.update(prior[svc["id"]])
                svc["criticality"] = prior[svc["id"]].get("criticality", PRIORITY_CRITICALITY[svc["priority"]])
        graph = {"devices": devices, "links": links, "services": services}
        provenance = "Reconstructed from legacy observation flags, saved service priorities and campus inventory"
    validate(graph)
    return graph, provenance


def measure(graph):
    validate(graph)
    devices, links, services = graph["devices"], graph["links"], graph["services"]
    origin_reached = reachable_nodes(devices, links)
    client_rows, reachable = client_paths(devices, links, services)
    clients = sorted(d["id"] for d in client_rows)
    pairs = {}
    weighted_up = weighted_total = critical_up = critical_total = 0
    for svc in services:
        level = svc["criticality"]
        weight = level_weight(level)
        for client in clients:
            ok = (client, svc["id"]) in reachable
            pairs[f"{client}/{svc['id']}"] = ok
            weighted_up += weight * ok
            weighted_total += weight
            if level == "critical":
                critical_up += ok
                critical_total += 1
    return {
        "reachable_pairs": sum(pairs.values()), "total_pairs": len(pairs),
        "weighted_availability": weighted_up / weighted_total,
        "critical_availability": critical_up / critical_total if critical_total else None,
        "service_status": {s["id"]: ("reachable" if s["endpoint"] in origin_reached else "unreachable")
                           for s in services},
        "paths": pairs,
    }


def apply_action(graph, action):
    if action not in ACTIONS:
        raise ValueError("Unknown simulated recovery action.")
    state = deepcopy(graph)
    links = {r["id"]: r for r in state["links"]}
    nodes = {r["id"]: r for r in state["devices"]}
    changed = False
    def change(item, initial, final):
        if item is not None and item["status"] == initial:
            item["status"] = final
            return True
        return False
    if action == "backup_path":
        link = links.get("backup")
        if link and link.get("is_backup"):
            changed = change(link, "standby", "up")
    elif action == "restore_primary":
        changed = change(links.get("primary"), "down", "up")
    elif action == "restart_server":
        changed = change(nodes.get("server"), "offline", "online")
    elif action == "reconnect_client":
        changed = change(nodes.get("student"), "offline", "online")
        changed = change(links.get("lab"), "down", "up") or changed
    measured = measure(state)
    for svc in state["services"]:
        # Graph experiments can establish reachability only. A path becoming reachable
        # does not produce a measured application RTT or clear a concurrent degradation.
        if measured["service_status"][svc["id"]] == "unreachable":
            svc["status"] = "offline"
        elif svc.get("status") == "offline":
            svc["status"] = "available"
    return state, changed


def compare(graph, history=None):
    history = history or {}
    config = scoring_policy()
    before = measure(graph)
    rows = []
    for action in ACTIONS:
        state, changed = apply_action(graph, action)
        after = measure(state)
        restored = sorted(k for k, up in after["paths"].items() if up and not before["paths"][k])
        lost = sorted(k for k, up in before["paths"].items() if up and not after["paths"][k])
        previous = history.get(action, {"verified": 0, "failed": 0, "rolled_back": 0})
        prior_adjustment = (previous["verified"] - previous["failed"] - previous["rolled_back"]) / (1 + sum(previous.values()))
        spec = config["actions"][action]
        gain = after["weighted_availability"] - before["weighted_availability"]
        score = config["pair_gain_multiplier"] * gain - spec["cost"] - spec["risk_cost"]
        score -= len(lost) * config["regression_penalty_per_path"]
        score += prior_adjustment * config["prior_outcome_adjustment_cap"]
        eligible = changed and bool(restored) and not lost
        if action == "defer":
            reason = "Preserve the baseline while the administrator investigates."
            score = 0
        elif not changed:
            reason = "The required component state is absent in this snapshot."
        else:
            reason = f"Independent graph trial restored {len(restored)} client/service paths and lost {len(lost)}."
        rows.append({"action": action, "label": spec["label"], "eligible": eligible, "score": round(score, 3),
                     "cost": spec["cost"], "risk_cost": spec["risk_cost"], "reason": reason,
                     "history": previous, "before": before, "after": after, "restored_pairs": restored,
                     "lost_pairs": lost})
    return sorted(rows, key=lambda r: (not (r["eligible"] or r["action"] == "defer"), -r["score"], r["action"]))
