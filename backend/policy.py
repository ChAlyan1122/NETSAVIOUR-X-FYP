"""Versioned business-impact rules shared by triage and the isolated recovery lab."""
import json
from pathlib import Path

RULES = json.loads(Path(__file__).with_name("priority_rules.json").read_text(encoding="utf-8"))
PRIORITY_CRITICALITY = {1: "critical", 2: "high", 3: "low"}


def level_weight(level):
    return RULES["criticality"][level]


def prioritize(record, services, lost_fraction, repeats=False):
    assessment = record["assessment"]
    severity = RULES["severity"][assessment["severity"]]
    target = next(s for s in services if s["id"] == record["service_id"])
    affected = [s for s in services if lost_fraction.get(s["id"], 0) or s["status"] == "degraded"]
    weights = {s["id"]: level_weight(s["criticality"]) for s in services}
    weighted_loss = sum(weights[key]*value for key, value in lost_fraction.items()) / sum(weights.values())
    outage = round(RULES["unreachable_pair_multiplier"] * weighted_loss)
    degraded = RULES["degraded_service_points"] if any(s["status"] == "degraded" for s in affected) else 0
    risk = record["fault_forecast"].get("risk_level") == "high"
    review = assessment["classification"] not in {"ordinary", "expected_load"} or risk
    importance = max([weights[s["id"]] for s in affected] + [weights[target["id"]]])
    exposure = round(RULES["at_risk_service_points"] * importance / max(RULES["criticality"].values())) if review else 0
    event = RULES["matching_event_points"] if record["event_names"] and review else 0
    forecast = RULES["forecast_warning_points"] if risk else 0
    repeat = RULES["repeat_points"] if repeats else 0
    factors = {"alert severity": severity, "weighted unreachable paths": outage, "degraded service": degraded,
               "service criticality": exposure, "scoped event": event, "forecast": forecast, "repeat": repeat}
    score = min(100, sum(factors.values()))
    level = next(name for name, minimum in sorted(RULES["levels"].items(), key=lambda item: -item[1])
                 if score >= minimum)
    return {"score": score, "level": level, "version": RULES["version"],
            "factors": [f"{key}: +{points}" for key, points in factors.items() if points] or ["No impact factors."]}
