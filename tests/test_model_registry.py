from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import hashlib
import json
import sqlite3

import pytest

from backend import model_registry as registry
from backend.ml import engine


@pytest.fixture
def models(tmp_path, monkeypatch):
    path = tmp_path / "registry.sqlite3"
    monkeypatch.setenv("NETSAVIOUR_MODEL_REGISTRY", str(path))
    engine._pinned_release.cache_clear()
    engine.load_model.cache_clear()
    model = json.loads((engine.ARTIFACTS / "model.json").read_bytes())
    report = json.loads((engine.ARTIFACTS / "report.json").read_bytes())

    def candidate(edit=None, report_edit=None):
        changed = deepcopy(model)
        if edit:
            edit(changed)
        encoded = json.dumps(changed, separators=(",", ":"), allow_nan=False).encode()
        evaluation = deepcopy(report)
        evaluation.update(model_sha256=hashlib.sha256(encoded).hexdigest(), model_name=changed["name"])
        if report_edit:
            report_edit(evaluation)
        directory = tmp_path / f"candidate-{len(list(tmp_path.glob('candidate-*')))}"
        directory.mkdir()
        (directory / "model.json").write_bytes(encoded)
        (directory / "report.json").write_text(json.dumps(evaluation), encoding="utf-8")
        return directory

    try:
        yield path, candidate
    finally:
        engine._pinned_release.cache_clear()
        engine.load_model.cache_clear()


def test_manual_promotion_is_paired_pinned_and_reversible(models):
    path, candidate = models
    initial = engine.load_model()
    original_bytes = (engine.ARTIFACTS / "model.json").read_bytes()
    folder = candidate(lambda model: model.update(name="Reviewed local linear candidate"))
    validation = registry.validate(folder, path)
    assert validation["passed"]
    assert validation["candidate"]["windows"] == 384
    assert set(validation["groups"]).isdisjoint(range(72))
    release = validation["release"]
    assert registry.change("promote", release, path)["active"] == release
    assert registry.change("promote", release, path)["changed"] is False
    # Process-pinned pair stays consistent until a server restart.
    assert engine.load_model()["artifact_sha256"] == initial["artifact_sha256"]
    assert engine.load_report()["model_sha256"] == initial["artifact_sha256"]
    engine._pinned_release.cache_clear()
    engine.load_model.cache_clear()
    active = engine.load_model()["artifact_sha256"]
    assert active == validation["model_sha256"] != initial["artifact_sha256"]
    assert engine.load_report()["model_sha256"] == active
    assert registry.change("rollback", release, path)["active"] == "bundled"
    engine._pinned_release.cache_clear()
    engine.load_model.cache_clear()
    assert engine.load_model()["artifact_sha256"] == initial["artifact_sha256"]
    assert (engine.ARTIFACTS / "model.json").read_bytes() == original_bytes
    assert [r["action"] for r in registry.status(path)["transitions"]] == ["rollback", "promote"]


def test_degraded_model_and_stale_approval_are_rejected(models):
    path, candidate = models
    bad = candidate(lambda model: model.update(weights=[0, 0, 0, 0], intercept=-30))
    failed = registry.validate(bad, path)
    assert not failed["passed"] and not failed["checks"]["f1"]
    with pytest.raises(ValueError, match="pass validation"):
        registry.change("promote", failed["release"], path)
    a = registry.validate(candidate(lambda model: model.update(name="First reviewed candidate")), path)
    b = registry.validate(candidate(lambda model: model.update(name="Second reviewed candidate")), path)
    registry.change("promote", a["release"], path)
    with pytest.raises(ValueError, match="currently selected"):
        registry.change("promote", b["release"], path)
    with pytest.raises(ValueError, match="current active"):
        registry.change("rollback", b["release"], path)


@pytest.mark.parametrize("edit,report_edit", [
    (lambda m: m.update(scale=[0, 1, 1, 1]), None),
    (lambda m: m.update(weights=[1, 2]), None),
    (lambda m: m.update(features=list(reversed(m["features"]))), None),
    (lambda m: m.update(threshold=10**400), None),
    (lambda m: m.update(kind="forest"), None),
    (None, lambda r: r.update(model_sha256="different")),
    (None, lambda r: r["groups"].update(training=[1000])),
    (None, lambda r: r["groups"].update(test=[40])),
    (None, lambda r: r.update(models=[])),
    (None, lambda r: r["models"][0].update(f1=2)),
])
def test_invalid_schema_provenance_and_reports_withhold_activation(models, edit, report_edit):
    path, candidate = models
    with pytest.raises(ValueError):
        registry.validate(candidate(edit, report_edit), path)
    assert registry.status(path)["active"] == "bundled"


def test_transaction_serializes_competing_promotion_and_detects_tamper(models):
    path, candidate = models
    valid = registry.validate(candidate(lambda model: model.update(name="Concurrency candidate")), path)
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(lambda _: registry.change("promote", valid["release"], path), range(2)))
    assert sum(r["changed"] for r in responses) == 1
    assert len(registry.status(path)["transitions"]) == 1
    with sqlite3.connect(path) as db:
        db.execute("UPDATE releases SET model=? WHERE id=?", (b"{}", valid["release"]))
    with pytest.raises(ValueError, match="integrity"):
        registry.active_pair(path)


def test_assurance_dependency_identity_changes_only_after_reload(models, tmp_path):
    from backend.assurance import _dependencies
    from backend import campus
    from backend.db import connect, initialize
    path, candidate = models
    with connect(initialize(tmp_path / "campus.sqlite3")) as db:
        captured = campus.observe(db, "link_failure")
        observation = db.execute("SELECT * FROM observations WHERE id=?", (captured["id"],)).fetchone()
        before = _dependencies(db, observation)
        accepted = registry.validate(candidate(lambda model: model.update(name="New identity")), path)
        registry.change("promote", accepted["release"], path)
        assert _dependencies(db, observation) == before
        engine.load_model.cache_clear()
        engine._pinned_release.cache_clear()
        after = _dependencies(db, observation)
        assert after != before
