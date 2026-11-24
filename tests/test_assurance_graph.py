from copy import deepcopy

import pytest

from backend import assurance_graph as assurance
from backend import recovery_graph as twin
from backend import simulator
from backend.db import connect, initialize


@pytest.fixture
def campus(tmp_path):
    db = connect(initialize(tmp_path / "assurance.sqlite3"))
    def capture(scenario):
        obs = simulator.sample(scenario, 37)
        devices, links, services = simulator.topology(db, obs)
        return obs, {"devices": devices, "links": links, "services": services}
    try:
        yield capture
    finally:
        db.close()


@pytest.mark.parametrize(("scenario", "expected", "allowed"), [
    ("link_failure", "primary", "backup_path"),
    ("server_down", "server", "restart_server"),
    ("device_offline", "student", "reconnect_client"),
])
def test_real_twin_probes_and_rise(campus, scenario, expected, allowed):
    obs, state = campus(scenario)
    orig = deepcopy(state)
    result = assurance.analyze(obs, state, twin.compare(state))
    assert result["contramind"]["state"] == "supported"
    assert result["contramind"]["leading"] == expected
    assert allowed in result["contramind"]["recommended_actions"]
    assert 0 < result["apre"]["used"] <= 3
    assert result["apre"]["posterior"] == {expected: 1}
    for step in result["apre"]["steps"]:
        assert step["expected_gain_bits"] > 0
        assert step["remaining_entropy_bits"] <= step["prior_entropy_bits"]
        assert step["outcome"] == step["expected_outcomes"][expected]
    assert result["rise"]["recommended_action"] == allowed
    row = next(r for r in result["rise"]["rows"] if r["action"] == allowed)
    assert row["admissible"] and row["scenarios"]
    assert row["score"] == sum(r["survived"] for r in row["scenarios"]) / len(row["scenarios"])
    assert all(r["component"] != expected for r in row["scenarios"])
    assert state == orig


def test_contradiction_and_revision_are_separate(campus):
    obs, state = campus("link_failure")
    obs["diagnosis"] = {"causes": [{"component": "server"}, {"component": "primary"}]}
    args = (obs, state, twin.compare(state))
    result = assurance.analyze(*args)["contramind"]
    assert result["revised"] and result["original_state"] == "contradicted"
    assert result["leading"] == "primary" and result["state"] == "supported"
    assert next(h for h in result["hypotheses"] if h["component"] == "server")["contradictions"]
    obs["server_up"] = False
    conflict = assurance.analyze(*args)["contramind"]
    assert conflict["state"] == "contradicted" and conflict["conflicts"]
    assert conflict["recommended_actions"] == []
    del obs["server_up"]
    missing = assurance.analyze(*args)["contramind"]
    assert missing["state"] == "insufficient_evidence" and missing["missing"] == ["server_up"]


def test_uncertainty_and_absence_of_structural_explanation(campus):
    obs, state = campus("congestion")
    abstain = assurance.analyze(obs, state, twin.compare(state))
    assert abstain["contramind"]["state"] == "insufficient_evidence"
    assert abstain["rise"]["recommended_action"] == "defer"
    empty = assurance.analyze(obs, state, twin.compare(state), budget=0)
    assert empty["apre"]["used"] == 0 and empty["apre"]["stop_reason"] == "budget_exhausted"
    obs["service_id"] = "unrecognized"
    assert assurance.experiment(obs, state)["stop_reason"] == "incomplete_topology_or_service"


def test_rise_threshold_eliminates_brittle_action_without_changing_immediate_evidence(campus):
    obs, state = campus("link_failure")
    checked = assurance.analyze(obs, state, twin.compare(state), minimum_survivability=0.65)
    results = {r["action"]: r for r in checked["rise"]["rows"]}
    assert checked["rise"]["immediate_choice"] == "backup_path"
    assert results["backup_path"]["immediate_eligible"] and not results["backup_path"]["admissible"]
    assert results["restore_primary"]["admissible"]
    assert checked["rise"]["recommended_action"] == "restore_primary"
    assert checked["rise"]["survivability_choice"] == "restore_primary"
    assert assurance.survivability(state, twin.compare(state), 1)["recommended_action"] == "defer"
    for service in state["services"]:
        service["criticality"] = "low"
    unavailable = assurance.survivability(state, twin.compare(state), 0)
    assert all(row["score"] is None and not row["admissible"] for row in unavailable["rows"])


def test_multifault_fails_safely_and_budget_validated(campus):
    obs, state = campus("server_down")
    obs["link_up"] = False
    next(link for link in state["links"] if link["id"] == "primary")["status"] = "down"
    challenged = assurance.analyze(obs, state, twin.compare(state))["contramind"]
    assert challenged["state"] == "insufficient_evidence" and not challenged["recommended_actions"]
    for invalid in (-1, 6, 0.5, True):
        with pytest.raises(ValueError):
            assurance.experiment(obs, state, budget=invalid)
    with pytest.raises(ValueError):
        assurance.survivability(state, twin.compare(state), float("nan"))
