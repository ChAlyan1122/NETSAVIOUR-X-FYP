"""Guarded fault inference and exact signed local explanations, without runtime ML wheels."""
import hashlib
import json
import logging
import math
from functools import lru_cache
from pathlib import Path

from .. import engine
from .trajectory import FEATURES, UNITS, extract, portal_down

ARTIFACT = Path(__file__).with_name("artifact.json")
VERSION = "portal-forecast-v1"
HORIZONS = (30, 60)
LOG = logging.getLogger(__name__)


def logit(p):
    p = max(.000001, min(.999999, p))
    return math.log(p / (1 - p))


def sigmoid(score):
    return 1.0 / (1.0 + math.exp(-max(-700, min(700, score))))


@lru_cache(maxsize=1)
def _load(path, mtime_ns, size):
    # The stat key reloads atomically replaced artifacts without restarting the application.
    data = json.loads(path.read_bytes())
    if data["version"] != VERSION or data["features"] != list(FEATURES):
        raise ValueError("Unsupported forecast feature schema.")
    content = json.dumps(data["models"], sort_keys=True, separators=(",", ":"), allow_nan=False)
    if hashlib.sha256(content.encode()).hexdigest() != data["model_sha256"]:
        raise ValueError("Forecast artifact fingerprint mismatch.")
    if sorted(int(h) for h in data["models"]) != list(HORIZONS):
        raise ValueError("Supported forecast horizons are missing.")
    return data


def load_bundle():
    stat = ARTIFACT.stat()
    return _load(ARTIFACT, stat.st_mtime_ns, stat.st_size)


def load_forecast_report():
    bundle = load_bundle()
    return {**bundle["report"], "model_version": VERSION, "model_sha256": bundle["model_sha256"]}


def calibrated_log_odds(model, vector):
    raw_probability = engine.score_vector(model["estimator"], vector)
    return model["cal_intercept"] + model["cal_slope"] * logit(raw_probability)


def shapley_at_reference(score, vector, reference):
    """Exact interventional Shapley game using one explicit reference vector."""
    n = len(vector)
    scores = []
    for mask in range(1 << n):
        hybrid = [v if mask & (1 << i) else reference[i] for i, v in enumerate(vector)]
        scores.append(score(hybrid))
    effects = []
    for i in range(n):
        bit = 1 << i
        total = 0.0
        for mask, prior in enumerate(scores):
            if not mask & bit:
                weight = 1 / (n * math.comb(n - 1, mask.bit_count()))
                total += weight * (scores[mask | bit] - prior)
        effects.append(total)
    return scores[0], effects


def _contributions(names, values, effects, units):
    return sorted(
        ({"feature": name, "value": value, "contribution": effect, "unit": unit}
         for name, value, effect, unit in zip(names, values, effects, units, strict=True)),
        key=lambda item: -abs(item["contribution"]),
    )


def explain_security(features):
    pending = {"status": "unknown", "model_version": None, "probability": None,
               "contributions": [], "baseline_log_odds": None, "units": "log_odds",
               "method": "Exact interventional linear SHAP in transformed feature space"}
    try:
        model = engine.load_model()
        pred = engine.predict_with_model(features, model)
        if model.get("kind") != "logistic":
            return {**pending, "reason": "This explanation requires the fitted linear security model."}
        transformed = engine.feature_vector(features)
        effects = [w * (v - mean) / scale for w, v, mean, scale in zip(
            model["weights"], transformed, model["mean"], model["scale"], strict=True)]
        return {**pending, "status": "scored", "probability": pred["probability"],
                "model_version": f"security-v{model['version']}", "model_name": model["name"],
                "model_sha256": model.get("artifact_sha256"), "baseline_log_odds": model["intercept"],
                "reason": "Positive contributions increase the classifier's suspicious log odds relative to its training means.",
                "uncertainty": "The synthetic classifier score is uncalibrated on real traffic. Contributions describe the model's response, not the cause of a fault.",
                "contributions": _contributions(engine.FEATURES, [features[k] for k in engine.FEATURES],
                                                effects, ("flows/s", "fraction", "destinations", "bytes/flow"))}
    except (OSError, KeyError, ValueError, TypeError, ArithmeticError, IndexError):
        LOG.info("Security explanation abstained for an unavailable model or unsupported inputs.")
        return {**pending, "reason": "Security model or required flow measurements are unavailable or unsupported."}


def predict_fault(history, horizon_seconds):
    sequence_ok = isinstance(history, (list, tuple)) and all(isinstance(row, dict) for row in history[-4:])
    latest = history[-1] if sequence_ok and history else {}
    result = {"status": "unknown", "probability": None, "risk_level": "unknown", "service_id": "exam",
              "device_id": "server", "timestamp": latest.get("timestamp"), "source": "simulated",
              "horizon_seconds": horizon_seconds, "model_version": VERSION, "features": {},
              "method": "Exact single-reference interventional SHAP on calibrated log odds",
              "units": "log_odds", "baseline_log_odds": None, "contributions": [],
              "uncertainty": "Calibration and warning metrics describe held-out synthetic runs from this simulator.",
              "recommended_check": "Check the sequence and measurement completeness."}
    try:
        if not sequence_ok:
            raise ValueError("Forecasting requires an ordered collection of observation objects.")
        if type(horizon_seconds) is not int or horizon_seconds not in HORIZONS:
            raise ValueError("Choose a supported future horizon of 30 or 60 seconds.")
        if history and portal_down(latest):
            return {**result, "status": "already_down", "reason": "The current link or application server is already down.",
                    "recommended_check": "Inspect the observed outage and impacted service dependencies."}
        features = extract(history)
        result["features"] = features
    except (KeyError, ValueError, TypeError, ArithmeticError) as exc:
        return {**result, "reason": str(exc)}
    try:
        bundle = load_bundle()
        model = bundle["models"][str(horizon_seconds)]
        vector = [features[key] for key in FEATURES]
        for value, (low, high) in zip(vector, model["bounds"], strict=True):
            if not low <= value <= high:
                return {**result, "reason": "Telemetry is outside the fitted simulator's operating envelope."}
        base, effects = shapley_at_reference(lambda x: calibrated_log_odds(model, x), vector, model["reference"])
        score = sigmoid(base + sum(effects))
        if not math.isfinite(score):
            raise ValueError("Non-finite calibrated score.")
        high = model["warning_threshold"]
        risk = "high" if score >= high else ("medium" if score >= high/2 else "low")
        check = ("Inspect the primary service path and server response on the next virtual probe."
                 if risk != "low" else "Continue collecting ten-second portal health measurements.")
        return {**result, "status": "scored", "risk_level": risk, "probability": score,
                "model_name": model["name"], "model_sha256": bundle["model_sha256"],
                "method": result["method"], "baseline_log_odds": base, "reference": model["reference"],
                "contributions": _contributions(FEATURES, vector, effects, UNITS),
                "reason": (f"Estimated probability of a primary-path or server outage in the next {horizon_seconds} simulated seconds. "
                           f"The high-warning threshold is {high:.0%} for this rare event."),
                "recommended_check": check, "warning_threshold": high}
    except (OSError, KeyError, IndexError, ValueError, TypeError, ArithmeticError):
        LOG.warning("Forecast withheld: local artifact unavailable, incompatible, or invalid.")
        return {**result, "reason": "The local forecast artifact is unavailable or incompatible."}
