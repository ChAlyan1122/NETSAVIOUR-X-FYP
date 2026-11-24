import math

import pytest

from backend.ml.forecast import explain_security, load_forecast_report, predict_fault, trajectory
from backend.ml.forecast import inference
from backend.ml.forecast.trajectory import HISTORY, extract, future_target, portal_down


def test_history_features_and_future_label_use_disjoint_times():
    rows = trajectory(826, "healthy")
    for i, row in enumerate(rows):
        row.update(latency_ms=20.0 + i * 2, packet_loss_pct=.5 + .1 * i)
    assert extract(rows[:4]) == pytest.approx({
        "latency_mean_ms": 23., "latency_trend_ms_per_step": 2.,
        "loss_mean_pct": .65, "loss_trend_pct_per_step": .1})
    features = extract(rows[:4])
    assert future_target(rows, 3, 3) == 0
    rows[6].update(server_up=False, latency_ms=None, packet_loss_pct=100)
    assert future_target(rows, 3, 3) == 1
    assert future_target(rows, 3, 2) == 0
    assert future_target(rows, 6, 3) is None
    assert future_target(rows, len(rows)-2, 3) is None
    assert extract(rows[:4]) == features


@pytest.mark.parametrize("horizon", [30, 60])
def test_exact_signed_attributions_reconstruct_calibrated_score(horizon):
    rows = trajectory(57, "link_failure")
    current = next(i for i, row in enumerate(rows) if portal_down(row)) - 2
    result = predict_fault(rows[:current+1], horizon)
    assert result["status"] == "scored" and 0 <= result["probability"] <= 1
    assert result["service_id"] == "exam" and result["model_sha256"]
    assert len(result["contributions"]) == 4
    summed = result["baseline_log_odds"] + sum(x["contribution"] for x in result["contributions"])
    assert inference.sigmoid(summed) == pytest.approx(result["probability"])
    values = [result["features"][name] for name in inference.FEATURES]
    model = inference.load_bundle()["models"][str(horizon)]
    assert summed == pytest.approx(inference.calibrated_log_odds(model, values))
    assert [abs(x["contribution"]) for x in result["contributions"]] == sorted(
        [abs(x["contribution"]) for x in result["contributions"]], reverse=True)


def test_security_explanation_reconstructs_stored_model_score():
    row = trajectory(17, "healthy")[5]
    result = explain_security(row["features"])
    assert result["status"] == "scored"
    log_odds = result["baseline_log_odds"] + sum(x["contribution"] for x in result["contributions"])
    assert result["probability"] == pytest.approx(inference.sigmoid(log_odds))
    assert explain_security({})["status"] == "unknown"


def test_forecast_refuses_independent_snapshots_gaps_and_missing_inputs():
    rows = trajectory(55, "healthy")[:HISTORY]
    assert predict_fault(rows[:2], 30)["status"] == "unknown"
    assert predict_fault(rows, 41)["status"] == "unknown"
    for key, val in (("trajectory_id","another"), ("simulation_step",55), ("latency_ms",float("nan")),
                     ("window_seconds",2), ("packet_loss_pct",-1), ("service_id","internet")):
        result = predict_fault(rows[:-1] + [{**rows[-1],key:val}], 30)
        assert result["status"] == "unknown" and result["probability"] is None
    assert predict_fault([None], 30)["status"] == "unknown"


def test_current_outage_is_an_observation_and_not_a_future_warning():
    for profile in ("link_failure", "server_down"):
        rows = trajectory(811, profile)
        assert predict_fault(rows, 60)["status"] == "already_down"
        assert trajectory(811, profile) == rows
    assert all(not portal_down(row) for row in trajectory(811,"congestion"))


def test_missing_or_corrupted_artifact_withholds_inference(monkeypatch, tmp_path):
    rows = trajectory(233, "healthy")[:4]
    file = tmp_path/"artifact.json"
    monkeypatch.setattr(inference,"ARTIFACT",file)
    assert predict_fault(rows,30)["probability"] is None
    file.write_text('{"version":"broken"}',encoding="utf-8")
    assert predict_fault(rows,30)["status"] == "unknown"


def test_report_contains_chronological_splits_and_measured_denominators():
    r = load_forecast_report()
    spans = list(r["run_id_splits_half_open"].values())
    assert all(left[1] <= right[0] for left, right in zip(spans,spans[1:]))
    assert [m["horizon_seconds"] for m in r["horizons"]] == [30,60]
    for h in r["horizons"]:
        metrics = h["test"]
        assert sum(sum(row) for row in metrics["confusion_matrix"]) == metrics["windows"]
        assert metrics["warned_episodes"] + metrics["missed_episodes"] == metrics["failure_episodes"]
        assert sum(x["windows"] for x in metrics["calibration_bins"]) == metrics["windows"]
        assert metrics["positive_windows"] < metrics["windows"]
        assert metrics["abstentions"] + metrics["windows"] == metrics["eligible_windows"]
        assert math.isfinite(metrics["brier_score"])
