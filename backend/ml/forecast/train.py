"""Train, calibrate and evaluate a future portal-fault model on bounded timed lab runs."""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import random
import statistics
import tempfile

import numpy as np
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, brier_score_loss, confusion_matrix,
                             f1_score, precision_score, recall_score, roc_auc_score)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ..engine import WINDOW_SECONDS, score_vector
from .inference import ARTIFACT, HORIZONS, VERSION, calibrated_log_odds, logit, sigmoid
from .trajectory import FEATURES, HISTORY, STEPS, collect, extract, future_target, portal_down

SEED = 68291
SPLITS = {"train": (0, 140), "select": (140, 175), "calibrate": (175, 215),
          "threshold": (215, 250), "test": (250, 310)}


def generate_runs():
    """Each run occupies its own simulated hour, ordered by increasing run index."""
    runs = []
    for index in range(SPLITS["test"][1]):
        rng = random.Random(SEED + 7307 * index)
        profile = rng.choices(["healthy", "congestion", "link_failure", "server_down"], [36, 29, 22, 13])[0]
        rows = collect(SEED + 7919 * index, profile, abrupt=rng.random() < .18)
        runs.append(rows)
    return runs


@dataclass
class Examples:
    x: np.ndarray
    y: np.ndarray
    run: np.ndarray
    step: np.ndarray
    onset: dict


def examples(runs, span, horizon):
    x, y, run, step, onset = [], [], [], [], {}
    for index in range(*span):
        rows = runs[index]
        first = next((j for j, r in enumerate(rows) if portal_down(r)), None)
        if first is not None:
            onset[index] = first
        for now in range(HISTORY - 1, len(rows)):
            label = future_target(rows, now, horizon // WINDOW_SECONDS)
            if label is None:
                continue
            values = extract(rows[now - HISTORY + 1:now + 1])
            x.append([values[key] for key in FEATURES])
            y.append(label)
            run.append(index)
            step.append(now)
    return Examples(np.asarray(x), np.asarray(y), np.asarray(run), np.asarray(step), onset)


def select_model(train, valid):
    candidates = [
        ("Standardized logistic regression",
         make_pipeline(StandardScaler(), LogisticRegression(C=.5, class_weight="balanced", random_state=SEED))),
        ("Random forest, 24 trees, depth 4",
         RandomForestClassifier(n_estimators=24, max_depth=4, min_samples_leaf=8, n_jobs=1,
                                class_weight="balanced_subsample", random_state=SEED)),
    ]
    ranking = []
    for name, model in candidates:
        model.fit(train.x, train.y)
        ap = average_precision_score(valid.y, model.predict_proba(valid.x)[:, 1])
        ranking.append({"name": name, "selection_average_precision": float(ap)})
    best = max(range(len(ranking)), key=lambda i: ranking[i]["selection_average_precision"])
    return *candidates[best], ranking


def export_estimator(model):
    if not isinstance(model, RandomForestClassifier):
        scaler, reg = (s[1] for s in model.steps)
        return {"kind": "logistic", "mean": scaler.mean_.tolist(), "scale": scaler.scale_.tolist(),
                "weights": reg.coef_[0].tolist(), "intercept": float(reg.intercept_[0])}
    trees = []
    for member in model.estimators_:
        tree = member.tree_
        nodes = []
        for i, feature in enumerate(tree.feature):
            if feature < 0:
                weights = tree.value[i][0]
                nodes.append([-1, float(weights[1] / sum(weights))])
            else:
                nodes.append([int(feature), float(tree.threshold[i]), int(tree.children_left[i]),
                              int(tree.children_right[i])])
        trees.append(nodes)
    return {"kind": "forest", "trees": trees}


def evaluate(data, scores, threshold):
    alarms = scores >= threshold
    tn, fp, fn, tp = confusion_matrix(data.y, alarms, labels=[0, 1]).ravel()
    lead_times = []
    for run_id, first_down in data.onset.items():
        eligible_alarms = data.step[(data.run == run_id) & (data.y == 1) & alarms]
        if len(eligible_alarms):
            lead_times.append(int((first_down - min(eligible_alarms)) * WINDOW_SECONDS))
    bins = []
    for i in range(5):
        group = (scores >= i/5) & ((scores < (i+1)/5) if i < 4 else (scores <= 1))
        if np.any(group):
            bins.append({"lower": i/5, "upper": (i+1)/5, "windows": int(sum(group)),
                         "mean_score": float(scores[group].mean()), "observed_rate": float(data.y[group].mean())})
    return {"windows": len(scores), "positive_windows": int(data.y.sum()), "positive_rate": float(data.y.mean()),
            "precision": float(precision_score(data.y, alarms, zero_division=0)), "recall": float(recall_score(data.y, alarms)),
            "f1": float(f1_score(data.y, alarms, zero_division=0)), "false_positive_rate": float(fp/(fp+tn)),
            "roc_auc": float(roc_auc_score(data.y, scores)), "average_precision": float(average_precision_score(data.y, scores)),
            "brier_score": float(brier_score_loss(data.y, scores)), "confusion_matrix": [[int(tn),int(fp)], [int(fn),int(tp)]],
            "failure_episodes": len(data.onset), "warned_episodes": len(lead_times),
            "missed_episodes": len(data.onset) - len(lead_times),
            "median_lead_seconds": float(statistics.median(lead_times)) if lead_times else None,
            "calibration_bins": bins}


def train_horizon(runs, horizon):
    splits = {k: examples(runs, span, horizon) for k, span in SPLITS.items()}
    train = splits["train"]
    name, estimator, candidates = select_model(train, splits["select"])
    exported = export_estimator(estimator)
    cal = splits["calibrate"]
    cal_logits = [[logit(p)] for p in estimator.predict_proba(cal.x)[:, 1]]
    calibrator = LogisticRegression(C=100, random_state=SEED).fit(cal_logits, cal.y)
    low, high = train.x.min(axis=0), train.x.max(axis=0)
    margin = .5 * (high-low)
    model = {"name": name, "estimator": exported, "cal_slope": float(calibrator.coef_[0,0]),
             "cal_intercept": float(calibrator.intercept_[0]), "reference": np.median(train.x, axis=0).tolist(),
             "bounds": np.column_stack([low-margin, high+margin]).tolist()}
    threshold_data = splits["threshold"]
    val_scores = np.array([sigmoid(calibrated_log_odds(model, v)) for v in threshold_data.x])
    thresholds = np.arange(1, 20)/20
    cutoff = float(max(thresholds, key=lambda v: f1_score(threshold_data.y, val_scores >= v, zero_division=0)))
    model["warning_threshold"] = cutoff
    test = splits["test"]
    raw_test = estimator.predict_proba(test.x)[:, 1]
    exported_test = [score_vector(exported, v) for v in test.x]
    np.testing.assert_allclose(raw_test, exported_test, rtol=1e-7, atol=1e-8)
    live_scores = np.array([sigmoid(calibrated_log_odds(model, v)) for v in test.x])
    bounds = np.array(model["bounds"])
    covered = np.all((test.x >= bounds[:, 0]) & (test.x <= bounds[:, 1]), axis=1)
    # Future iterations may have abstentions. Score the supported population and report coverage.
    accepted = Examples(test.x[covered], test.y[covered], test.run[covered], test.step[covered], test.onset)
    metrics = evaluate(accepted, live_scores[covered], cutoff)
    metrics.update(eligible_windows=len(test.y), abstentions=int(sum(~covered)),
                   raw_brier=float(brier_score_loss(accepted.y, raw_test[covered])),
                   train_prevalence_brier=float(brier_score_loss(accepted.y, np.full(len(accepted.y), train.y.mean()))))
    # Transparent comparator uses the identical trailing means on the same test population.
    static = ((accepted.x[:, 0] >= 100) | (accepted.x[:, 2] >= 2)).astype(float)
    return model, {"horizon_seconds": horizon, "model_name": name, "warning_threshold": cutoff,
                   "threshold_rule": "Maximum F1 on independent threshold runs; first/smallest tie wins.",
                   "candidate_scores": candidates,
                   "split_counts": {k: {"windows": len(d.y), "positive": int(d.y.sum())} for k,d in splits.items()},
                   "test": metrics, "rule_baseline": evaluate(accepted, static, .5)}


def main(destination=ARTIFACT):
    runs = generate_runs()
    models, results = {}, []
    for horizon in HORIZONS:
        models[str(horizon)], metrics = train_horizon(runs, horizon)
        results.append(metrics)
    fingerprint = hashlib.sha256(json.dumps(models,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
    bundle = {"version": VERSION, "features": list(FEATURES), "models": models, "model_sha256": fingerprint,
              "report": {"source": "synthetic timed campus simulator", "seed": SEED, "sklearn": sklearn.__version__,
                         "run_windows": STEPS, "window_seconds": WINDOW_SECONDS, "history_windows": HISTORY,
                         "total_runs": len(runs), "run_id_splits_half_open": SPLITS, "horizons": results,
                         "target": "First observed exam server or primary-link outage in the next H seconds while currently up.",
                         "limitations": ["Same simulator family for training and testing; no campus traces.",
                                         "Abrupt failures and transient congestion can be missed or falsely flagged.",
                                         "Lead time is simulated time among correctly warned failure runs.",
                                         "Overlapping windows are dependent. Runs never cross split boundaries."]}}
    path = Path(destination)
    with tempfile.NamedTemporaryFile("w",dir=path.parent,delete=False,encoding="utf-8") as stream:
        json.dump(bundle,stream,allow_nan=False,indent=1)
        scratch = Path(stream.name)
    scratch.replace(path)
    for result in results:
        print(f"{result['horizon_seconds']}s  {result['model_name']}  held-out AP {result['test']['average_precision']:.4f}")
    return bundle


if __name__ == "__main__":
    main()
