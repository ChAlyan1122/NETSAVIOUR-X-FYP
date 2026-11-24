"""Run from project root: python -m backend.recovery_study. No live database is opened."""
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from . import recovery_graph as graph
from .db import connect, initialize
from .diagnosis import diagnose
from .ml.assessment import assess
from .ml.engine import load_report, predict
from .ml.synthetic import generate_group
from .simulator import topology


def study(db):
    detection_report = load_report()
    counters = {p: Counter() for p in ("A", "B", "C", "same_menu_order")}
    totals = Counter()
    causes = Counter()
    outcomes = Counter()
    for group in detection_report["groups"]["test"]:
        for row in generate_group(group, detection_report["seed"]):
            health = row.health
            obs = {**health, "packet_loss_pct": health["loss_pct"], "features": row.features,
                   "connection_count": round(10*row.features["flows_per_sec"]),
                   "traffic_mbps": row.features["flows_per_sec"]*8*row.features["mean_bytes_per_flow"]/1e6,
                   "event_names": ["Scheduled lab event"] if row.context_matches else [], "fault_forecast": {}}
            obs["prediction"] = predict(row.features)
            policy = assess(row.features, obs["prediction"], health, row.context_matches)
            obs["assessment"] = {**policy, "classification": policy["proposed_c"]}
            devices, links, services = topology(db, obs)
            state = {"devices": devices, "links": links, "services": services}
            trials = graph.compare(state)
            choices = {candidate["action"]: candidate for candidate in trials}
            before = choices["defer"]["before"]
            broken = before["reachable_pairs"] != before["total_pairs"]
            totals.update(windows=1, impaired_windows=int(broken), initial_pairs=before["reachable_pairs"],
                          possible_pairs=before["total_pairs"])
            injected = {component for flag, component in (("server_up","server"),("device_up","student"),("link_up","primary"))
                        if health[flag] is False}
            if len(injected) == 1:
                rankings = diagnose(obs, state)["causes"]
                component = next(iter(injected))
                causes[component + "_windows"] += 1
                causes[component + "_top1"] += bool(rankings and rankings[0]["component"] == component)
            fixed = {name: "backup_path" if policy[key] == "network_fault" and choices["backup_path"]["eligible"] else "defer"
                     for name,key in (("A", "baseline_a"), ("B","baseline_b"))}
            fixed["C"] = trials[0]["action"]
            fixed["same_menu_order"] = next((a for a in ("restore_primary","restart_server","reconnect_client","backup_path")
                                             if choices[a]["eligible"]), "defer")
            for name, action in fixed.items():
                choice = choices[action]
                after = choice["after"]
                count = counters[name]
                count.update(executions=int(action != "defer"), restored_paths=len(choice["restored_pairs"]),
                             lost_paths=len(choice["lost_pairs"]), resulting_pairs=after["reachable_pairs"],
                             resolved_windows=int(broken and after["reachable_pairs"] == after["total_pairs"]),
                             changes_on_intact_graph=int(not broken and action != "defer"),
                             critical_availability_sum=after["critical_availability"],
                             weighted_availability_sum=after["weighted_availability"], action_cost=choice["cost"])
                outcomes[(name,action)] += 1
    models = []
    for name,count in counters.items():
        models.append({"name": name, "executions": count["executions"], "restored_paths": count["restored_paths"],
                       "lost_paths": count["lost_paths"], "resolved_windows": count["resolved_windows"],
                       "impaired_windows": totals["impaired_windows"], "action_cost_units": count["action_cost"],
                       "changes_on_intact_graph": count["changes_on_intact_graph"],
                       "path_availability": count["resulting_pairs"] / totals["possible_pairs"],
                       "critical_availability": count["critical_availability_sum"] / totals["windows"],
                       "weighted_availability": count["weighted_availability_sum"] / totals["windows"],
                       "actions": {action:outcomes[name,action] for action in graph.ACTIONS}})
    return {
        "source":"simulated", "windows":totals["windows"], "days":len(detection_report["groups"]["test"]),
        "seed":detection_report["seed"], "model_sha256":detection_report["model_sha256"],
        "policy_sha256":graph.policy_fingerprint(),
        "baseline_path_availability": totals["initial_pairs"]/totals["possible_pairs"], "models":models,
        "root_cause_top1":{c:{"correct":causes[c+"_top1"], "windows":causes[c+"_windows"]}
                           for c in ("primary","server","student")},
        "protocol":[
            "All four policies receive the same held-out observations and an independently reset graph for every window.",
            "A and B gate the legacy backup-path proposal on the corresponding network-fault classification. A feasible graph trial is required.",
            "C compares the allowlisted graph interventions plus deferral. A same-menu control picks the first feasible intervention in fixed order.",
            "Offline strategy comparisons assume approval. No user decisions or production response times were simulated.",
            "Weighted availability averages criticality-weighted client/service connectivity. Critical availability averages paths to critical services only.",
            "Root-cause top-1 counts use windows with exactly one injected offline component. The ranker sees simulator flags, so this measures diagnostic consistency.",
            "Each episode contributes correlated windows. The fixed topology and broader action menu limit generalization. Loss-only and application-level faults cannot be repaired by this graph.",
        ],
    }


if __name__ == "__main__":
    with TemporaryDirectory() as scratch:
        path = initialize(Path(scratch)/"study.sqlite3")
        db = connect(path)
        try:
            result = study(db)
        finally:
            db.close()
    destination = Path(__file__).with_name("recovery_report.json")
    destination.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    print(f"{result['windows']} paired windows evaluated. Wrote {destination.name}")
