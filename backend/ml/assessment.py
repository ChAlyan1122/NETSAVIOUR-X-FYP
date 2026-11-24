"""The same deterministic decision rules are called by both the API and the study."""

import math

from .engine import feature_vector

LOAD_THRESHOLD = 140


def health_findings(health):
    observations = []
    symptoms = []
    for key, symptom in (("link_up", "Link down"), ("server_up", "Server unavailable"),
                         ("device_up", "Device disconnected")):
        if health.get(key) is False:
            symptoms.append(symptom)
            observations.append(f"{key} = false")
    loss, latency = health.get("loss_pct"), health.get("latency_ms")
    valid_loss = isinstance(loss, (float, int)) and not isinstance(loss, bool) and 0 <= loss <= 100
    valid_latency = (isinstance(latency, (float, int)) and not isinstance(latency, bool)
                     and math.isfinite(latency) and latency >= 0)
    hard_fault = bool(symptoms)
    if valid_loss and loss >= 2:
        symptoms.append("Packet loss")
        observations.append(f"Loss {loss:.1f}%")
        hard_fault |= loss >= 8
    if valid_latency and latency >= 100:
        symptoms.append("High latency")
        observations.append(f"Latency {latency:.1f} ms")
    complete = valid_loss and valid_latency and all(
        isinstance(health.get(key), bool) for key in ("link_up", "server_up", "device_up")
    )
    return hard_fault, symptoms, observations, complete


def baseline_a(features, health):
    """Conventional threshold monitoring with access to the same health measurements."""
    try:
        feature_vector(features)
        scored = True
    except ValueError:
        scored = False
    fault, symptoms, _, complete = health_findings(health)
    if scored and (features["failed_ratio"] >= .30 or features["unique_destinations"] >= 65):
        return "security_review"
    if fault:
        return "network_fault"
    if symptoms:
        return "degraded"
    if not scored or not complete:
        return "unknown"
    return "unexplained_load" if features["flows_per_sec"] >= LOAD_THRESHOLD else "ordinary"


def model_decision(features, prediction, health, context_matches):
    fault, symptoms, _, complete = health_findings(health)
    if prediction["label"] == "suspicious":
        return "security_review"
    if fault:
        return "network_fault"
    if symptoms:
        return "degraded"
    if prediction["status"] != "scored" or not complete:
        return "unknown"
    if features["flows_per_sec"] >= LOAD_THRESHOLD:
        return "expected_load" if context_matches else "unexplained_load"
    return "ordinary"


GUIDANCE = {
    "ordinary": ("normal", "No configured indicator crossed its review threshold.", "Continue monitoring the next window."),
    "expected_load": ("normal", "Elevated volume is consistent with a matching scheduled event.", "Track service health until the event ends."),
    "unexplained_load": ("warning", "Elevated volume has no matching event in scope.", "Check the service owner and compare adjacent windows."),
    "security_review": ("critical", "Flow measurements resemble suspicious synthetic training examples.", "Review authorized flow records and service logs for corroboration."),
    "network_fault": ("critical", "An availability or severe loss indicator suggests a technical fault.", "Check the affected endpoint, service and its virtual path."),
    "degraded": ("warning", "Queueing, congestion or endpoint pressure could explain the impairment.", "Compare latency, loss and application status in adjacent windows."),
    "unknown": ("unknown", "Available observations are insufficient for a full assessment.", "Check collection completeness and model availability."),
}


def assess(features, prediction, health, context_matches):
    """B and C share a model and health logic. Only the event-context switch changes."""
    baseline = model_decision(features, prediction, health, False)
    proposed = model_decision(features, prediction, health, context_matches)
    _, symptoms, evidence, _ = health_findings(health)
    severity, explanation, action = GUIDANCE[proposed]
    explanations, actions = [explanation], [action]
    if prediction["status"] == "scored":
        evidence.extend([f"Flow rate {features['flows_per_sec']:.1f}/s", prediction["reason"]])
    else:
        evidence.append(prediction["reason"])
    if proposed == "security_review" and symptoms:
        explanations.append("A concurrent network fault or congestion remains possible.")
        actions.append("Inspect the affected virtual path separately from the flow review.")
    return {"baseline_a": baseline_a(features, health), "baseline_b": baseline, "proposed_c": proposed,
            "severity": severity, "symptoms": symptoms, "evidence": evidence,
            "explanations": explanations, "actions": actions}
