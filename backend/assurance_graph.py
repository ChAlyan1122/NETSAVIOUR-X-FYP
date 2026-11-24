"""Evidence challenge, adaptive diagnosis and second-failure trials on the in-memory campus graph."""
from collections import defaultdict
from copy import deepcopy
import json
import math
from pathlib import Path
import random

from . import recovery_graph as twin


POLICY = json.loads(Path(__file__).with_name("assurance_policy.json").read_text(encoding="utf-8"))
HYPOTHESES = ("primary", "server", "student", "none")
COMPONENTS = {
    "primary": ("links", "primary", "up", "down", "link_up"),
    "server": ("devices", "server", "online", "offline", "server_up"),
    "student": ("devices", "student", "online", "offline", "device_up"),
}
REMEDIES = {"primary": ["backup_path", "restore_primary"], "server": ["restart_server"],
            "student": ["reconnect_client"], "none": []}


def _item(state, group, component):
    return next((r for r in state[group] if r["id"] == component), None)


def _worlds(state):
    # Only vary the three specified fault families. Preserve every other edge,
    # service dependency, criticality and role at its captured value.
    normal = deepcopy(state)
    for group, key, healthy, _, _ in COMPONENTS.values():
        item = _item(normal, group, key)
        if item is None:
            return {}
        item["status"] = healthy
    lab = _item(normal, "links", "lab")
    if lab is None:
        return {}
    lab["status"] = "up"
    worlds = {"none": normal}
    for cause, (group, key, _, failed, _) in COMPONENTS.items():
        world = deepcopy(normal)
        _item(world, group, key)["status"] = failed
        if cause == "student":
            _item(world, "links", "lab")["status"] = "down"
        worlds[cause] = world
    return worlds


def _probe(name, state, service_id):
    if name == "all_client_paths":
        return twin.measure(state)["reachable_pairs"]
    if name == "application_reach":
        return sum(ok for pair, ok in twin.measure(state)["paths"].items()
                   if pair.rsplit("/", 1)[-1] == service_id)
    component = {"primary_state": "primary", "host_state": "server", "student_state": "student"}[name]
    group, key, _, _, _ = COMPONENTS[component]
    return _item(state, group, key)["status"]


def _normalize(weights):
    total = sum(weights.values())
    return {key: value / total for key, value in weights.items()} if total else {}


def _entropy(weights):
    return -sum(p * math.log2(p) for p in weights.values() if p > 0)


def _information(belief, outcomes):
    partitions = defaultdict(dict)
    for hypothesis, probability in belief.items():
        partitions[outcomes[hypothesis]][hypothesis] = probability
    return _entropy(belief) - sum(sum(group.values()) * _entropy(_normalize(group))
                                  for group in partitions.values())


def experiment(obs, state, *, budget=3, order="adaptive", seed=0):
    """Return each discriminating experiment and measured outcome. No sockets or host changes."""
    if type(budget) is not int or not 0 <= budget <= POLICY["max_experiments"]:
        raise ValueError("Diagnostic budget must be an integer from zero to five.")
    if order not in {"adaptive", "fixed", "random", "exhaustive"}:
        raise ValueError("Unsupported experiment order.")
    causes = (obs.get("diagnosis") or {}).get("causes") or []
    original = causes[0].get("component") if causes else None
    belief = _normalize({h: 1 + POLICY["prior_vote"] * (h == original) for h in HYPOTHESES})
    steps, first_options = [], []
    worlds = _worlds(state)
    service = obs.get("service_id")
    reason = "budget_exhausted"
    names = list(POLICY["experiment_costs"])
    if order == "random":
        random.Random(seed).shuffle(names)
    if not worlds or not any(s["id"] == service for s in state["services"]):
        reason = "incomplete_topology_or_service"
        names = []
    elif budget:
        predictions = {name: {h: _probe(name, world, service) for h, world in worlds.items()}
                       for name in names}
        while names and len(steps) < budget:
            if len(belief) <= 1 and order != "exhaustive":
                reason = "sufficient_evidence"
                break
            options = []
            for name in names:
                gain = _information(belief, predictions[name])
                cost = POLICY["experiment_costs"][name]
                options.append({"experiment": name, "expected_gain_bits": gain, "cost": cost,
                                "utility": gain - POLICY["cost_lambda"] * cost})
            if not steps:
                first_options = options
            chosen = max(options, key=lambda row: row["utility"]) if order == "adaptive" else options[0]
            if order == "adaptive" and chosen["utility"] <= 0:
                reason = "insufficient_expected_benefit"
                break
            name = chosen["experiment"]
            actual = _probe(name, state, service)
            before = _entropy(belief)
            belief = _normalize({h: p for h, p in belief.items() if predictions[name][h] == actual})
            steps.append({**chosen, "outcome": actual, "prior_entropy_bits": before,
                          "remaining_entropy_bits": _entropy(belief) if belief else None,
                          "expected_outcomes": predictions[name]})
            names.remove(name)
            if not belief:
                reason = "outside_hypothesis_family"
                break
        if len(belief) == 1:
            reason = "exhaustive_complete" if order == "exhaustive" and not names else "sufficient_evidence"
    return {"version": POLICY["version"], "budget": budget, "used": len(steps), "order": order,
            "options": first_options, "steps": steps, "stop_reason": reason, "posterior": belief,
            "remaining_entropy_bits": _entropy(belief) if belief else None,
            "cost_units": sum(s["cost"] for s in steps)}


def challenge(obs, state, apre):
    ranked = (obs.get("diagnosis") or {}).get("causes") or []
    original = ranked[0].get("component") if ranked else None
    missing, conflicts, down, evidence = [], [], set(), {}
    stamp = obs.get("timestamp")
    for component, (group, key, up, _, flag) in COMPONENTS.items():
        item = _item(state, group, key)
        if item is None or type(obs.get(flag)) is not bool:
            missing.append(flag)
            continue
        available = item["status"] == up
        if not available:
            down.add(component)
        if obs[flag] != available:
            conflicts.append(f"{flag}={obs[flag]} conflicts with {group}/{key}={item['status']}.")
        evidence[component] = {"source": "recorded_component_state", "field": flag,
                               "available": available, "timestamp": stamp,
                               "reliability": "direct simulated state", "relevance": "component-specific"}
    expected_down = set(down) | ({"lab"} if "student" in down else set())
    other_faults = sorted({r["id"] for group in ("devices", "links") for r in state[group]
                           if r.get("status") in ("offline", "down") and r["id"] not in expected_down})
    belief = apre["posterior"]
    inferred = next(iter(belief)) if len(belief) == 1 else None
    if conflicts:
        status, reason = "contradicted", "Recorded component flags disagree with the captured graph."
    elif missing or obs.get("source") != "simulated":
        status, reason = "insufficient_evidence", "Required simulated evidence is missing or unsupported."
    elif len(down) > 1 or other_faults:
        status, reason = "insufficient_evidence", "The recorded faults exceed the supported single-cause experiment model."
    elif inferred is None:
        status, reason = "insufficient_evidence", "The available diagnostic experiments have not isolated a cause."
    elif inferred == "none" or down != {inferred}:
        status, reason = "insufficient_evidence", "The graph experiments do not establish a supported structural repair."
    else:
        status, reason = "supported", f"Measured experiment outcomes and component state agree on {inferred}."
    hypotheses = []
    for h in HYPOTHESES:
        support, against = [], []
        if h in evidence:
            (against if evidence[h]["available"] else support).append(evidence[h])
        for step in apre["steps"]:
            agrees = step["expected_outcomes"][h] == step["outcome"]
            (support if agrees else against).append({"source": step["experiment"], "timestamp": stamp,
                                                     "reliability": "isolated graph measurement",
                                                     "relevance": "discriminating" if len(set(step["expected_outcomes"].values())) > 1 else "shared",
                                                     "expected": step["expected_outcomes"][h],
                                                     "observed": step["outcome"]})
        hypotheses.append({"component": h, "posterior": belief.get(h, 0),
                           "support": support, "contradictions": against})
    hypotheses.sort(key=lambda row: (-row["posterior"], row["component"]))
    revised = status == "supported" and original is not None and original != inferred
    return {"state": status, "reason": reason, "original": original, "leading": inferred,
            "revised": revised, "original_state": "contradicted" if revised else status,
            "recorded_alternatives": [c.get("component") for c in ranked[1:]],
            "conflicts": conflicts, "missing": missing, "unmodelled_components": other_faults,
            "evidence_timestamp": stamp, "hypotheses": hypotheses,
            "recommended_actions": REMEDIES[inferred] if status == "supported" else []}


def _second_trials(after, scenarios):
    rows = []
    costs = twin.scoring_policy()["actions"]
    for group, key, weight in scenarios:
        broken = deepcopy(after)
        component = _item(broken, group, key)
        component["status"] = "down" if group == "links" else "offline"
        immediate = twin.measure(broken)
        available = immediate["critical_availability"]
        best, best_action = available, "defer"
        options = []
        if POLICY["maximum_followup_actions"] not in (0, 1):
            raise ValueError("The bounded survivor simulator supports a maximum of zero or one follow-up action.")
        for action in twin.ACTIONS if POLICY["maximum_followup_actions"] else ():
            if action == "defer" or costs[action]["cost"] > POLICY["maximum_followup_cost"]:
                continue
            restored, changed = twin.apply_action(broken, action)
            if not changed:
                continue
            measured = twin.measure(restored)
            if any(was and not measured["paths"][k] for k, was in immediate["paths"].items()):
                continue
            if measured["reachable_pairs"] <= immediate["reachable_pairs"]:
                continue
            options.append(action)
            recovery = measured["critical_availability"]
            if recovery is not None and recovery > best:
                best, best_action = recovery, action
        rows.append({"component": key, "group": group, "weight": weight, "remaining_options": options,
                     "critical_after_failure": available, "critical_after_followup": best,
                     "followup_action": best_action, "survived": best == 1.0 if best is not None else None})
    return rows


def survivability(state, candidates, minimum_survivability=0.5):
    if type(minimum_survivability) not in (float, int) or not 0 <= minimum_survivability <= 1:
        raise ValueError("The minimum survivability score must be between zero and one.")
    scenarios = [(group, key, weight) for group, key, weight in POLICY["secondary_failures"]
                 if (item := _item(state, group, key)) and item["status"] in ("up", "standby", "online")]
    rows = []
    for candidate in candidates:
        action = candidate["action"]
        repaired, changed = twin.apply_action(state, action)
        immediate = twin.measure(repaired)
        eligible = bool(candidate["eligible"] and changed and not candidate["lost_pairs"])
        # The no-op baseline is independently measured; impossible changes have no second-stage trial.
        trials = _second_trials(repaired, scenarios) if eligible or action == "defer" else []
        supported = trials and all(t["survived"] is not None for t in trials)
        score = (sum(t["weight"] * t["survived"] for t in trials) / sum(t["weight"] for t in trials)
                 if supported else None)
        admissible = eligible and score is not None and score >= minimum_survivability
        if not eligible:
            reason = "Baseline retained." if action == "defer" else "Immediate trial did not establish a safe gain."
        elif score is None:
            reason = "Critical-service coverage or a paired second failure is unavailable."
        else:
            reason = "Meets configured survivability minimum." if admissible else "Below configured survivability minimum."
        rows.append({"action": action, "immediate_eligible": eligible, "admissible": admissible,
                     "score": score, "reason": reason, "immediate_score": candidate["score"],
                     "immediate_critical": immediate["critical_availability"], "scenarios": trials})
    feasible = [r for r in rows if r["immediate_eligible"]]
    measured = [r for r in feasible if r["score"] is not None]
    allowed = [r for r in feasible if r["admissible"]]
    return {"version": POLICY["version"], "minimum": minimum_survivability,
            "immediate_choice": max(feasible, key=lambda r: r["immediate_score"])["action"] if feasible else "defer",
            "survivability_choice": max(measured, key=lambda r: (r["score"], r["immediate_score"]))["action"] if measured else "defer",
            "recommended_action": max(allowed, key=lambda r: r["immediate_score"])["action"] if allowed else "defer",
            "rows": rows, "followup_action_limit": POLICY["maximum_followup_actions"],
            "followup_cost_limit": POLICY["maximum_followup_cost"]}


def analyze(obs, graph, candidates, *, budget=3, minimum_survivability=0.5):
    twin.validate(graph)
    apre = experiment(obs, graph, budget=budget)
    return {"contramind": challenge(obs, graph, apre), "apre": apre,
            "rise": survivability(graph, candidates, minimum_survivability)}
