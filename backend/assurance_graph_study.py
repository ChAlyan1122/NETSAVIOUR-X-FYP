"""Paired B/C/D research experiments. Run with python -m backend.assurance_graph_study."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import platform
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from . import assurance_graph as assurance
from . import recovery_graph as twin
from .db import connect, initialize
from .diagnosis import diagnose
from .ml.assessment import assess
from .ml.engine import load_report, predict
from .ml.synthetic import generate_group
from .simulator import topology


def _ranking(counter, names, truth):
    rank = names.index(truth) + 1 if truth in names else None
    counter["trials"] += 1
    counter["top1"] += int(rank == 1)
    counter["top2"] += int(rank is not None and rank <= 2)
    counter["reciprocal_rank_sum"] += 1 / rank if rank else 0


def _compare_diagnosis(obs, state, truth, scores, conflicts):
    for scenario in ("clean", "incorrect_first_hypothesis"):
        observation = deepcopy(obs)
        if scenario == "incorrect_first_hypothesis":
            other = {"primary": "server", "server": "student", "student": "primary"}[truth]
            observation["diagnosis"]["causes"].insert(0, {"component": other, "cause": "Injected stale lead"})
        _ranking(scores[scenario]["baseline"], [r["component"] for r in observation["diagnosis"]["causes"]], truth)
        start = perf_counter_ns()
        result = assurance.challenge(observation, state, assurance.experiment(observation, state))
        scores[scenario]["challenge"]["elapsed_ms"] += (perf_counter_ns() - start) / 1e6
        names = [r["component"] for r in result["hypotheses"] if r["posterior"] > 0] if result["state"] == "supported" else []
        _ranking(scores[scenario]["challenge"], names, truth)
    conflicting = {**obs, "link_up": not obs["link_up"]}
    challenged = assurance.challenge(conflicting, state, assurance.experiment(conflicting, state))
    conflicts["trials"] += 1
    conflicts["contradiction_detected"] += int(challenged["state"] == "contradicted")
    conflicts["change_withheld"] += int(not challenged["recommended_actions"])


def _compare_order(obs, state, truth, seed, counters):
    for order, totals in counters.items():
        start = perf_counter_ns()
        # B/C/D share observations. For C all policies get equal initial hypotheses.
        result = assurance.experiment({**obs, "diagnosis": {}}, state, budget=5 if order == "exhaustive" else 3,
                                      order=order, seed=seed)
        totals["elapsed_ms"] += (perf_counter_ns() - start) / 1e6
        totals["trials"] += 1
        totals["identified"] += int(result["posterior"] == {truth: 1})
        totals["tests"] += result["used"]
        totals["cost_units"] += result["cost_units"]


def _compare_recovery(state, counters, minimum):
    candidates = twin.compare(state)
    rise = assurance.survivability(state, candidates, minimum)
    costs = {r["action"]: r["cost"] for r in candidates}
    rows = {r["action"]: r for r in rise["rows"]}
    for strategy, field in (("immediate", "immediate_choice"), ("second_failure", "survivability_choice"),
                            ("escrow", "recommended_action")):
        action = rise[field]
        row = rows[action]
        totals = counters[strategy]
        totals["trials"] += 1
        totals["deferrals"] += int(action == "defer")
        totals["immediate_repairs"] += int(row["immediate_eligible"])
        totals["action_cost"] += costs[action]
        totals["critical_after_initial_sum"] += row["immediate_critical"]
        # Count a two-stage success only when the initial recovery also succeeded.
        trials = row["scenarios"]
        totals["second_scenarios"] += len(trials)
        totals["two_stage_successes"] += sum(r["survived"] and row["immediate_eligible"] for r in trials)
        totals["second_stage_critical_sum"] += sum(r["critical_after_followup"] for r in trials)


def _collect(db, reduced, check_cancel):
    base = load_report()
    groups = base["groups"]["test"][:2] if reduced else base["groups"]["test"]
    seed = base["seed"]
    ranking = {case: {variant: Counter() for variant in ("baseline", "challenge")}
               for case in ("clean", "incorrect_first_hypothesis")}
    order = {policy: Counter() for policy in ("adaptive", "fixed", "random", "exhaustive")}
    recovery = {policy: Counter() for policy in ("immediate", "second_failure", "escrow")}
    conflicts = Counter()
    stratum = Counter()
    minimum = 0.65
    start = perf_counter_ns()
    for group in groups:
        for row in generate_group(group, seed):
            if row.index:
                continue  # First window per episode prevents counting overlapping windows as independent replicas.
            if check_cancel:
                check_cancel()
            h = row.health
            obs = {**h, "source": "simulated", "service_id": "exam",
                   "packet_loss_pct": h["loss_pct"], "features": row.features,
                   "connection_count": round(row.features["flows_per_sec"] * 10),
                   "traffic_mbps": row.features["flows_per_sec"] * row.features["mean_bytes_per_flow"] * 8e-6,
                   "event_names": ["Scheduled event"] if row.context_matches else [], "fault_forecast": {}}
            obs["prediction"] = predict(row.features)
            pol = assess(row.features, obs["prediction"], h, row.context_matches)
            obs["assessment"] = {**pol, "classification": pol["proposed_c"]}
            devices, links, services = topology(db, obs)
            state = {"devices": devices, "links": links, "services": services}
            obs["diagnosis"] = diagnose(obs, state)
            injected = [component for component, spec in assurance.COMPONENTS.items() if not h[spec[-1]]]
            if len(injected) > 1:
                stratum["unsupported_multiple"] += 1
                continue
            truth = injected[0] if injected else "none"
            stratum[truth] += 1
            if injected:
                _compare_diagnosis(obs, state, truth, ranking, conflicts)
                _compare_recovery(state, recovery, minimum)
            _compare_order(obs, state, truth, seed + sum(stratum.values()), order)
    for policies in ranking.values():
        for metrics in policies.values():
            metrics["mrr"] = metrics["reciprocal_rank_sum"] / metrics["trials"] if metrics["trials"] else None
    return {
        "version": assurance.POLICY["version"], "source": "synthetic campus-day generator",
        "seed": seed, "test_days": groups, "sampling": "First window of every held-out episode.",
        "strata": dict(stratum), "model_sha256": base["model_sha256"], "minimum_survivability": minimum,
        "B": {"hypothesis": "Independent graph measurements can correct an incorrect first structural diagnosis.",
              "conditions": ranking, "conflicting_sensor": conflicts},
        "C": {"hypothesis": "Adaptive selection reduces the number or cost of experiments at comparable identification.",
              "methods": order, "budget": 3, "exhaustive_reference_budget": 5},
        "D": {"hypothesis": "A survivability constraint changes recovery choice and can improve paired second-failure results.",
              "methods": recovery, "scope": "Single structural fault episodes with the same second failures across policies."},
        "elapsed_ms": (perf_counter_ns() - start) / 1e6, "python": platform.python_version(),
        "machine": platform.machine(), "platform": platform.system(),
    }


def study(db=None, *, reduced=False, check_cancel=None):
    """Use a disposable seeded database by default; supplied DB is read only."""
    if db is not None:
        return _collect(db, reduced, check_cancel)
    with TemporaryDirectory() as folder:
        conn = connect(initialize(Path(folder) / "study.sqlite3"))
        try:
            return _collect(conn, reduced, check_cancel)
        finally:
            conn.close()


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
