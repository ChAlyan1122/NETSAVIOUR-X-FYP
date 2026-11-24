"""Fit a robust anomaly baseline, evaluate it, and run a three-client FedAvg study."""
from bisect import bisect_right
import json
import math
from random import Random
from statistics import median, quantiles

from .ml.engine import feature_vector, predict
from .ml.engine import load_model
from .ml.synthetic import SEED, generate_group
from .reliability import ARTIFACT, distance, measures


def windows(groups):
    return [row for day in groups for row in generate_group(day)]


def fit_reference():
    train, validation, test = (windows(r) for r in (range(42),range(42,54),range(54,72)))
    benign = [feature_vector(w.features) for w in train if w.truth in {"ordinary","expected_load"}]
    reference = {"version":"campus-robust-distance-1","training_source":"synthetic campus days 0–41",
                 "n_training":len(benign),"median":[],"iqr":[],"cuts":[],"frequencies":[]}
    for column in zip(*benign):
        q = quantiles(column,n=4,method="inclusive")
        reference["median"].append(median(column))
        reference["iqr"].append(max(.000001,q[2]-q[0]))
    # Drift compares the overall training mix, independent of the clean anomaly reference.
    for column in zip(*(feature_vector(w.features) for w in train)):
        cuts = sorted(set(quantiles(column,n=5,method="inclusive")))
        counts = [.5]*(len(cuts)+1)
        for v in column:
            counts[bisect_right(cuts,v)] += 1
        reference["cuts"].append(cuts)
        reference["frequencies"].append([n/sum(counts) for n in counts])
    distances = [distance(feature_vector(w.features),reference) for w in validation if w.truth in {"ordinary","expected_load"}]
    threshold = quantiles(distances,n=100,method="inclusive")[94]
    reference["threshold"] = threshold
    seen = [(distance(feature_vector(w.features),reference)>threshold,w.truth in {"ordinary","expected_load"}) for w in test]
    reference["test"] = {"windows":len(test),"reference_like_windows":sum(ok for _,ok in seen),
                         "flagged_reference_like":sum(f and ok for f,ok in seen),"flagged_total":sum(f for f,_ in seen),
                         "definition":"Unusual distance relative to ordinary or scheduled training flows."}
    pairs = [(p["probability"],int(w.truth=="security_review")) for w in test
             if (p:=predict(w.features)).get("probability") is not None]
    reference["security_reference"] = measures(pairs, load_model()["threshold"])
    reference["security_model_sha256"] = load_model()["artifact_sha256"]
    reference["security_reference_n"] = len(pairs)
    return reference


def fedavg():
    rng = Random(SEED+73)
    cohorts = [[],[],[]]
    def example(row):
        v = feature_vector(row.features)
        return ([1., v[0]-4.5, (v[1]-.2)*5, v[2]-3, v[3]-6.5], int(row.truth=="security_review"))
    for row in windows(range(42)):
        x,y = example(row)
        site = rng.choices(range(3),weights=(1,3,6) if y else (6,3,1))[0]
        cohorts[site].append((x,y))
    def probability(w,x):
        return 1/(1+math.exp(-sum(a*b for a,b in zip(w,x,strict=True))))
    def train_local(sample, weights, epochs):
        weights = weights.copy()
        for _ in range(epochs):
            gradient = [0.]*len(weights)
            for x,y in sample:
                error = probability(weights,x)-y
                for i,value in enumerate(x):
                    gradient[i] += error*value
            weights = [w-.65*g/len(sample) for w,g in zip(weights,gradient,strict=True)]
        return weights
    weights = [0.]*5
    for _ in range(8):
        # Coordinator receives five coefficients and a record count per participant.
        updates = [(len(s),train_local(s,weights,3)) for s in cohorts]
        weights = [sum(n*w[i] for n,w in updates)/sum(n for n,_ in updates) for i in range(5)]
    held = [example(row) for row in windows(range(54,72))]
    def evaluate(w):
        return measures([(probability(w,x),y) for x,y in held])
    return {"seed":SEED+73,"rounds":8,"local_epochs":3,"held_out_windows":len(held),
            "federated":evaluate(weights),"pooled_control":evaluate(train_local(sum(cohorts,[]),[0.]*5,24)),
            "sites":[{"windows":len(s),"positive_fraction":sum(y for _,y in s)/len(s),
                      "local_only":evaluate(train_local(s,[0.]*5,24))} for s in cohorts],
            "scope":"Simulated non-IID organizations in one process. No differential privacy or secure aggregation."}


if __name__ == "__main__":
    ref = fit_reference()
    ref["edgemind"] = fedavg()
    temporary = ARTIFACT.with_suffix(".tmp")
    temporary.write_text(json.dumps(ref,indent=2,allow_nan=False),encoding="utf-8")
    temporary.replace(ARTIFACT)
    print("Saved anomaly reference and measured held-out EdgeMind comparison.")
