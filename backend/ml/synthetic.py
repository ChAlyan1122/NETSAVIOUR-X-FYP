"""Seeded offline telemetry generator. It emits numeric observations and sends no traffic."""

import random
from dataclasses import dataclass

from .engine import WINDOW_SECONDS

SEED = 48127
SCENARIOS = {
    "A": "Routine campus activity", "B": "Legitimate examination load",
    "C": "Suspicious activity outside an event", "D": "Suspicious activity during an event",
    "E": "Technical fault", "F": "Degradation with ambiguous cause",
}


@dataclass(frozen=True)
class Window:
    group: int
    episode: str
    index: int
    scenario: str
    features: dict
    health: dict
    context_matches: bool
    truth: str
    reachable: bool


def generate_group(group, seed=SEED):
    """One group models a campus-day with its own load and telemetry nuisance effects."""
    rng = random.Random(seed + 9973 * group)
    day_rate = rng.uniform(.79, 1.24)
    day_latency = rng.uniform(-9, 14)
    scenario_order = list(SCENARIOS) * 2
    rng.shuffle(scenario_order)
    for episode_id, scenario in enumerate(scenario_order):
        security = scenario in ("C", "D")
        exam = scenario in ("B", "D")
        # The schedule has omissions and unrelated entries. It never sets security truth.
        context_matches = rng.random() < (.84 if exam else .13)
        subtle = security and rng.random() < .23
        noisy_benign = not security and rng.random() < .11
        unscheduled_load = scenario == "A" and rng.random() < .16
        high_volume = exam or unscheduled_load or (scenario in ("C", "F") and rng.random() < .52)
        fault = rng.choice(("device_up", "link_up", "server_up", "loss")) if scenario == "E" else None
        if security and rng.random() < .10:
            fault = "link_up"
        truth = {
            "A": "unexplained_load" if unscheduled_load else "ordinary", "B": "expected_load",
            "C": "security_review", "D": "security_review", "E": "network_fault", "F": "degraded",
        }[scenario]
        # Episode-level latent profile, then independent measurement noise for each window.
        rate = rng.uniform(145, 255) if high_volume else rng.uniform(35, 112)
        if security and not subtle:
            failed, destinations, size = rng.uniform(.18, .58), rng.uniform(34, 92), rng.uniform(220, 650)
        elif subtle or noisy_benign:
            failed, destinations, size = rng.uniform(.07, .34), rng.uniform(16, 55), rng.uniform(370, 1080)
        else:
            failed, destinations, size = rng.uniform(.02, .14), rng.uniform(4, 29), rng.uniform(510, 1530)
        if scenario in ("E", "F"):
            failed += rng.uniform(.02, .11)
        for idx in range(4):
            count = max(10, round(rng.gauss(rate * day_rate, 16) * WINDOW_SECONDS))
            unsuccessful = min(count, max(0, round(rng.gauss(failed, .04) * count)))
            feature_values = {
                "flows_per_sec": count / WINDOW_SECONDS,
                "failed_ratio": unsuccessful / count,
                "unique_destinations": min(count, max(1, round(rng.gauss(destinations, 7.0)))),
                "mean_bytes_per_flow": max(32, round(rng.gauss(size, 110), 2)),
            }
            loss = max(0, rng.gauss(.5, .64))
            latency = max(3, rng.gauss(43 + day_latency + (14 if high_volume else 0), 15))
            if scenario == "F":
                loss, latency = max(0, rng.gauss(3.1, 1.4)), max(8, rng.gauss(108 + day_latency, 22))
            if fault == "loss":
                loss = max(2, rng.gauss(13, 4))
            health = {"device_up": fault != "device_up", "link_up": fault != "link_up",
                      "server_up": fault != "server_up", "latency_ms": round(latency, 2),
                      "loss_pct": round(loss, 3)}
            # This binary service check models a route from the observing client to its portal.
            reachable = all(health[k] for k in ("device_up", "link_up", "server_up"))
            yield Window(group, f"{group}-{episode_id}", idx, scenario, feature_values,
                         health, context_matches, truth, reachable)
