"""Small, data-only model reader. Live prediction needs only Python's standard library."""

import hashlib
import json
import math
import os
import struct
from functools import lru_cache
from pathlib import Path

FEATURES = ("flows_per_sec", "failed_ratio", "unique_destinations", "mean_bytes_per_flow")
ARTIFACTS = Path(__file__).resolve().parent / "artifacts"
MODEL_VERSION = 1
WINDOW_SECONDS = 10


def feature_vector(features):
    """Validate measured units before transforming. A silent window cannot be scored."""
    if not isinstance(features, dict):
        raise ValueError("A feature object is required.")
    values = []
    for name in FEATURES:
        value = features.get(name)
        if isinstance(value, bool) or not isinstance(value, (float, int)):
            raise ValueError(f"Missing or non-numeric feature: {name}.")
        try:
            value = float(value)
        except OverflowError as exc:
            raise ValueError(f"Out-of-range feature: {name}.") from exc
        if not math.isfinite(value) or value < 0:
            raise ValueError(f"{name} must be finite and non-negative.")
        values.append(value)
    flows, failed, destinations, size = values
    if flows == 0:
        raise ValueError("No completed flows in this observation window.")
    if flows * WINDOW_SECONDS < 10:
        raise ValueError("Fewer than 10 flows in the window; insufficient evidence for this model.")
    if failed > 1:
        raise ValueError("failed_ratio must be between 0 and 1.")
    if destinations < 1 or not destinations.is_integer():
        raise ValueError("unique_destinations must be a positive integer.")
    if destinations / WINDOW_SECONDS > flows:
        raise ValueError("Destination count exceeds the number of observed flows.")
    return [math.log1p(flows), failed, math.log1p(destinations), math.log1p(size)]


@lru_cache(maxsize=1)
def _pinned_release(path):
    from ..model_registry import active_pair
    return active_pair(path)


def registry_path():
    default = Path(__file__).resolve().parents[2] / "runtime" / "security-models.sqlite3"
    return Path(os.environ.get("NETSAVIOUR_MODEL_REGISTRY") or default)


@lru_cache(maxsize=1)
def load_model():
    selected = _pinned_release(registry_path())
    encoded = selected[0] if selected else (ARTIFACTS / "model.json").read_bytes()
    model = json.loads(encoded)
    if model["version"] != MODEL_VERSION or tuple(model["features"]) != FEATURES:
        raise ValueError("Model feature schema or format version does not match.")
    model["artifact_sha256"] = hashlib.sha256(encoded).hexdigest()
    return model


def load_report():
    selected = _pinned_release(registry_path())
    report = json.loads(selected[1] if selected else (ARTIFACTS / "report.json").read_bytes())
    if report.get("model_sha256") != load_model()["artifact_sha256"]:
        raise ValueError("The evaluation report and active model have different fingerprints. Finish training and restart the API.")
    return report


def score_vector(model, vector):
    if model["kind"] == "logistic":
        logit = model["intercept"] + sum(
            w * (v - m) / s
            for w, v, m, s in zip(model["weights"], vector, model["mean"], model["scale"], strict=True)
        )
        return 1 / (1 + math.exp(-max(-700.0, min(700.0, logit))))
    if model["kind"] != "forest":
        raise ValueError("Unknown model type.")
    scores = []
    # The sklearn forest converts inputs to float32 before comparing tree thresholds.
    vector = struct.unpack("4f", struct.pack("4f", *vector))
    for tree in model["trees"]:
        index = 0
        while tree[index][0] >= 0:
            feature, threshold, left, right = tree[index]
            child = left if vector[feature] <= threshold else right
            if not index < child < len(tree):
                raise ValueError("Invalid tree in the local model artifact.")
            index = child
        scores.append(tree[index][1])
    return sum(scores) / len(scores)


def predict_with_model(features, model):
    vector = feature_vector(features)
    for name, (low, high) in model["operating_bounds"].items():
        if not low <= features[name] <= high:
            raise ValueError(f"{name} is outside the synthetic model's supported range.")
    probability = score_vector(model, vector)
    if not math.isfinite(probability) or not 0 <= probability <= 1:
        raise ValueError("Invalid score from the local model artifact.")
    suspicious = probability >= model["threshold"]
    return {
        "status": "scored",
        "probability": probability,
        "label": "suspicious" if suspicious else "ordinary",
        "model_name": model["name"],
        "model_version": model["version"],
        "training_source": model["source"],
        "model_sha256": model.get("artifact_sha256"),
        "reason": f"Simulated training data; model score {probability:.3f}, review threshold {model['threshold']:.2f}.",
    }


def predict(features):
    """A model score measures resemblance to the training labels, not proof of intrusion."""
    try:
        return predict_with_model(features, load_model())
    except OSError:
        return {"status": "unknown", "probability": None, "label": "unknown",
                "reason": "The local model artifact is unavailable."}
    except (ValueError, KeyError, IndexError, TypeError, ZeroDivisionError, OverflowError) as exc:
        return {"status": "unknown", "probability": None, "label": "unknown", "reason": str(exc)}
