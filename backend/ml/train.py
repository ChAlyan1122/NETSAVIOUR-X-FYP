"""Run from project root: python -m backend.ml.train"""

import hashlib
import json
import random
import statistics
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .assessment import LOAD_THRESHOLD, baseline_a, model_decision
from .engine import ARTIFACTS, FEATURES, MODEL_VERSION, WINDOW_SECONDS, feature_vector, predict_with_model, score_vector
from .synthetic import SCENARIOS, SEED, generate_group

TRAIN_GROUPS, VALIDATION_GROUPS, TEST_GROUPS = range(42), range(42, 54), range(54, 72)
DESCRIPTIONS = {
    "A": "Static security, load and health thresholds",
    "B": "Flow classifier plus health and load thresholds",
    "C": "Same flow classifier and health logic with event context",
}


def samples(groups):
    rows = [row for group in groups for row in generate_group(group)]
    # Reject incomplete rows before fit, with a visible count. No label-based filtering.
    data, labels, valid = [], [], []
    failures = Counter()
    for row in rows:
        try:
            vector = feature_vector(row.features)
        except ValueError as exc:
            failures[str(exc)] += 1
            continue
        data.append(vector)
        labels.append(int(row.truth == "security_review"))
        valid.append(row)
    return np.asarray(data), np.asarray(labels), valid, dict(failures)


def fit_candidates(x, y, x_valid, y_valid):
    candidates = []
    for c in (.1, 1.0):
        candidates.append((f"Standardized logistic regression C={c}",
                           make_pipeline(StandardScaler(), LogisticRegression(C=c, random_state=SEED))))
    for depth in (3, 5):
        candidates.append((f"Random forest depth={depth}",
                           RandomForestClassifier(n_estimators=24, max_depth=depth,
                                                  min_samples_leaf=8, n_jobs=1, random_state=SEED)))
    ranking = []
    for name, estimator in candidates:
        estimator.fit(x, y)
        score = f1_score(y_valid, estimator.predict(x_valid), zero_division=0)
        ranking.append({"candidate": name, "validation_security_f1": float(score)})
    index = max(range(len(candidates)), key=lambda i: ranking[i]["validation_security_f1"])
    return *candidates[index], ranking


def export_model(name, estimator, training):
    model = {"version": MODEL_VERSION, "features": list(FEATURES), "threshold": .5,
             "source": "simulated", "name": name, "sklearn_version": sklearn.__version__}
    # Operational guard: abstain on large extrapolations; derive envelope from training alone.
    bounds = {}
    for key in FEATURES:
        low, high = min(row.features[key] for row in training), max(row.features[key] for row in training)
        margin = (high - low) * .5
        bounds[key] = [max(0, low - margin), high + margin]
    model["operating_bounds"] = bounds
    if isinstance(estimator, RandomForestClassifier):
        trees = []
        for member in estimator.estimators_:
            tree = member.tree_
            nodes = []
            for i, feature in enumerate(tree.feature):
                if feature < 0:
                    weights = tree.value[i][0]
                    nodes.append([-1, float(weights[1] / sum(weights))])
                else:
                    nodes.append([int(feature), float(tree.threshold[i]),
                                  int(tree.children_left[i]), int(tree.children_right[i])])
            trees.append(nodes)
        model.update(kind="forest", trees=trees)
    else:
        scale, classifier = estimator.steps[0][1], estimator.steps[1][1]
        model.update(kind="logistic", mean=scale.mean_.tolist(), scale=scale.scale_.tolist(),
                     weights=classifier.coef_[0].tolist(), intercept=float(classifier.intercept_[0]))
    return model


def summarize(rows, decisions, durations):
    truth = [row.truth for row in rows]
    episode_delays = defaultdict(list)
    tp = tn = fp = fn = 0
    quiet = unnecessary = 0
    unplanned = unplanned_reviewed = 0
    for row, actual, guessed in zip(rows, truth, decisions, strict=True):
        positive, flagged = actual == "security_review", guessed == "security_review"
        tp += positive and flagged
        tn += not positive and not flagged
        fp += not positive and flagged
        fn += positive and not flagged
        if positive:
            delays = episode_delays[row.episode]
            if flagged:
                delays.append((row.index + 1) * WINDOW_SECONDS)
        if actual in ("ordinary", "expected_load"):
            quiet += 1
            unnecessary += guessed not in ("ordinary", "expected_load", "unknown")
        if actual == "unexplained_load":
            unplanned += 1
            unplanned_reviewed += guessed == "unexplained_load"
    first = [min(values) for values in episode_delays.values() if values]
    def ratio(a, b):
        return a / b if b else None
    return {
        "accuracy": (tp + tn) / len(rows), "precision": ratio(tp, tp + fp),
        "recall": ratio(tp, tp + fn), "f1": ratio(2 * tp, 2 * tp + fp + fn),
        "false_positive_rate": ratio(fp, fp + tn), "confusion_matrix": [[tn, fp], [fn, tp]],
        "incident_accuracy": sum(a == b for a, b in zip(truth, decisions)) / len(rows),
        "unnecessary_alert_rate": ratio(unnecessary, quiet), "quiet_windows": quiet,
        "unnecessary_alerts": unnecessary, "median_inference_ms": statistics.median(durations),
        "unplanned_load_identification_rate": ratio(unplanned_reviewed, unplanned), "unplanned_windows": unplanned,
        "median_detection_seconds": statistics.median(first) if first else None,
        "detected_episodes": len(first), "positive_episodes": len(episode_delays),
        "missed_episodes": len(episode_delays) - len(first),
        "abstentions": decisions.count("unknown"),
    }


def paired_context_interval(rows, decisions):
    # Resample whole campus-days together so neighboring windows are never treated as independent.
    counts = defaultdict(lambda: [0, 0])
    for row, b, c in zip(rows, decisions["B"], decisions["C"], strict=True):
        if row.truth in ("ordinary", "expected_load"):
            quiet_labels = ("ordinary", "expected_load", "unknown")
            counts[row.group][0] += int(c not in quiet_labels) - int(b not in quiet_labels)
            counts[row.group][1] += 1
    daily = list(counts.values())
    rng = random.Random(SEED + 7)
    differences = []
    for _ in range(1000):
        selected = rng.choices(daily, k=len(daily))
        differences.append(sum(d[0] for d in selected) / sum(d[1] for d in selected))
    low, high = np.percentile(differences, [2.5, 97.5])
    return {"metric": "C minus B unnecessary alert rate", "sampling_unit": "held-out campus-day",
            "resamples": 1000, "lower_95": float(low), "upper_95": float(high)}


def evaluate(model, rows):
    decisions, metrics = {}, []
    for code in DESCRIPTIONS:
        durations, labels = [], []
        for row in rows:
            start = time.perf_counter_ns()
            if code == "A":
                decision = baseline_a(row.features, row.health)
            else:
                try:
                    pred = predict_with_model(row.features, model)
                except ValueError:
                    pred = {"status": "unknown", "label": "unknown"}
                decision = model_decision(row.features, pred, row.health, code == "C" and row.context_matches)
            durations.append((time.perf_counter_ns() - start) / 1e6)
            labels.append(decision)
        decisions[code] = labels
        metrics.append({"name": code, "description": DESCRIPTIONS[code], **summarize(rows, labels, durations)})
    scenarios = []
    for scenario, name in SCENARIOS.items():
        indices = [i for i, row in enumerate(rows) if row.scenario == scenario]
        scenarios.append({
            "scenario": scenario, "name": name, "count": len(indices),
            "critical_service_availability": sum(rows[i].reachable for i in indices) / len(indices),
            "by_model": {code: sum(labels[i] == rows[i].truth for i in indices) / len(indices)
                         for code, labels in decisions.items()},
        })
    return metrics, scenarios, paired_context_interval(rows, decisions)


def atomic_write(path, data):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False, suffix=".tmp") as stream:
        stream.write(data)
        temp = Path(stream.name)
    temp.replace(path)


def main():
    x, y, train, train_rejected = samples(TRAIN_GROUPS)
    xv, yv, validation, validation_rejected = samples(VALIDATION_GROUPS)
    name, estimator, ranking = fit_candidates(x, y, xv, yv)
    model = export_model(name, estimator, train)
    xt, _, heldout, test_rejected = samples(TEST_GROUPS)
    # This is an export-fidelity check, not a second round of model selection.
    np.testing.assert_allclose([score_vector(model, row) for row in xt],
                               estimator.predict_proba(xt)[:, 1], rtol=1e-7, atol=1e-7)
    models, scenarios, interval = evaluate(model, heldout)
    serialized = json.dumps(model, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    report = {
        "source": "simulated", "dataset": "NETSAVIOUR X synthetic campus windows v1",
        "model_name": name, "model_sha256": hashlib.sha256(serialized.encode()).hexdigest(),
        "seed": SEED, "sklearn_version": sklearn.__version__, "window_seconds": WINDOW_SECONDS,
        "groups": {"training": list(TRAIN_GROUPS), "validation": list(VALIDATION_GROUPS), "test": list(TEST_GROUPS)},
        "train_windows": len(train), "validation_windows": len(validation), "test_windows": len(heldout),
        "test_groups": len(TEST_GROUPS), "training_candidates": ranking,
        "training_positive_windows": int(y.sum()),
        "training_feature_ranges": {key: [min(r.features[key] for r in train), max(r.features[key] for r in train)]
                                    for key in FEATURES},
        "rejected_rows": {"train": train_rejected, "validation": validation_rejected, "test": test_rejected},
        "models": models, "scenarios": scenarios, "paired_context_interval": interval,
        "load_threshold_flows_per_sec": LOAD_THRESHOLD,
        "limitations": [
            "All measurements, security labels, service checks and schedules in this study are simulated.",
            "Group splits protect complete campus-days and episodes; train and test share the same generator.",
            "A positive security outcome is a security review. Unexplained-load and fault alerts are counted separately.",
            "The quiet-window false-alert denominator includes ordinary and expected-load ground truth only.",
            "B and C share the security score and health rules. Their security metrics are equal by construction.",
            "Calendar matches are simulated, including omissions and incidental matches. Live calendar integration is evaluated separately.",
            "Detection delay uses 10-second windows and excludes missed episodes; counts are reported alongside it.",
            "Compute timing is machine-dependent and excludes HTTP, persistence and sampling delay.",
            "Availability is simulated reachability from the observation point, not application-level uptime.",
        ],
    }
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    atomic_write(ARTIFACTS / "model.json", serialized)
    atomic_write(ARTIFACTS / "report.json", json.dumps(report, indent=2, allow_nan=False))
    print(f"Saved {name}; held-out windows = {len(heldout)}, days = {len(TEST_GROUPS)}.")


if __name__ == "__main__":
    main()
