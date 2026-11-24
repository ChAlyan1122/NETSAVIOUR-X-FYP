import hashlib
import io
import json

import pytest

from backend.ml.assessment import assess
from backend.ml import engine
from backend.ml.engine import ARTIFACTS, FEATURES, load_model, load_report, predict
from backend.ml.replay import aggregate
from backend.ml.synthetic import generate_group


def features():
    return dict(zip(FEATURES, (202.0, .04, 12, 980.0)))


def health():
    return {"link_up": True, "server_up": True, "device_up": True, "latency_ms": 21, "loss_pct": .3}


@pytest.mark.parametrize("name,bad", [
    ("failed_ratio", None), ("mean_bytes_per_flow", float("nan")), ("failed_ratio", 1.01),
    ("unique_destinations", 4.5), ("flows_per_sec", False), ("flows_per_sec", 0),
    ("flows_per_sec", "20"), ("mean_bytes_per_flow", -1), ("flows_per_sec", 1e15),
])
def test_invalid_or_unsupported_flows_abstain(name, bad):
    result = predict({**features(), name: bad})
    assert result["status"] == "unknown" and result["probability"] is None


def test_context_changes_only_load_disposition():
    flows = features()
    pred = predict(flows)
    assert pred["status"] == "scored" and pred["label"] == "ordinary"
    decision = assess(flows, pred, health(), True)
    assert decision["baseline_b"] == "unexplained_load"
    assert decision["proposed_c"] == "expected_load"
    assert assess(flows, pred, health(), False)["proposed_c"] == "unexplained_load"
    suspect = {**flows, "failed_ratio": .46, "unique_destinations": 68, "mean_bytes_per_flow": 310}
    for event in (False, True):
        result = assess(suspect, predict(suspect), {**health(), "link_up": False}, event)
        assert result["proposed_c"] == "security_review"
        assert "Link down" in result["symptoms"]


def test_down_path_preserves_evidence_even_when_score_unavailable():
    res = assess({}, predict({}), {**health(), "link_up": False, "latency_ms": None, "loss_pct": 100}, True)
    assert res["proposed_c"] == "network_fault"
    assert "Packet loss" in res["symptoms"]
    assert assess({}, predict({}), health(), True)["proposed_c"] == "unknown"


def test_model_and_report_match_and_splits_do_not_share_groups():
    report = load_report()
    assert load_model()["source"] == report["source"] == "simulated"
    assert predict(features())["model_sha256"] == report["model_sha256"]
    assert hashlib.sha256((ARTIFACTS / "model.json").read_bytes()).hexdigest() == report["model_sha256"]
    groups = report["groups"]
    assert max(groups["training"]) < min(groups["validation"]) <= max(groups["validation"]) < min(groups["test"])
    assert len(groups["test"]) == report["test_groups"]
    for item in report["models"]:
        assert sum(sum(row) for row in item["confusion_matrix"]) == report["test_windows"]
        assert item["detected_episodes"] + item["missed_episodes"] == item["positive_episodes"]
    assert sum(item["count"] for item in report["scenarios"]) == report["test_windows"]
    by_name = {m["name"]: m for m in report["models"]}
    assert by_name["B"]["confusion_matrix"] == by_name["C"]["confusion_matrix"]
    assert set(row["scenario"] for row in report["scenarios"]) == set("ABCDEF")


def test_generator_is_reproducible_and_groups_vary():
    assert list(generate_group(1)) == list(generate_group(1))
    assert list(generate_group(0))[0].features != list(generate_group(1))[0].features


def test_mismatched_report_is_unavailable(tmp_path, monkeypatch):
    (tmp_path / "report.json").write_text('{"model_sha256":"old"}', encoding="utf-8")
    monkeypatch.setattr(engine, "ARTIFACTS", tmp_path)
    monkeypatch.setattr(engine, "load_model", lambda: {"artifact_sha256": "active"})
    with pytest.raises(ValueError, match="different fingerprints"):
        engine.load_report()


def test_offline_replay_handles_out_of_order_rows_and_missing_bytes():
    base = {"proto": "tcp", "ts": 22, "uid": "a", "id.resp_h": "192.0.2.1", "orig_bytes": 40,
            "resp_bytes": 60, "conn_state": "SF"}
    fixture = [base, {**base, "ts": 12, "uid": "b", "orig_bytes": None},
               {**base, "ts": 24, "uid": "c", "conn_state": "REJ"},
               {**base, "ts": 31, "uid": "d"}]
    windows = list(aggregate(io.StringIO("\n".join(map(json.dumps, fixture))), 10, 34))
    assert [row["start_unix"] for row in windows] == [10, 20]
    assert windows[0]["features"] is None
    assert windows[1]["features"] == dict(zip(FEATURES, (.2, .5, 1, 100)))
    assert "192.0.2.1" not in json.dumps(windows)


def test_unassignable_record_rejects_export():
    with pytest.raises(ValueError, match="Line 1"):
        list(aggregate(['{"proto":"tcp"}'], 0, 20))
