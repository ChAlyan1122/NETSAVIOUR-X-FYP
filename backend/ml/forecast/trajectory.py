"""Contiguous controlled windows built on the existing edge simulator."""
import math
import random

from ... import simulator
from ..engine import WINDOW_SECONDS

STEPS = 48
PROFILES = ("healthy", "congestion", "link_failure", "server_down")


def collect(seed, profile, *, abrupt=False):
    """One synthetic eight-minute run. Fault labels come from observed service state."""
    if profile not in PROFILES:
        raise ValueError("Unknown trajectory profile.")
    rng = random.Random(f"forecast-trajectory-v1/{seed}/{profile}")
    failure = profile in {"link_failure", "server_down"}
    onset = rng.randint(27, 37)
    ramp = rng.randint(6, 13)
    strength = rng.uniform(.60, 1.35)
    base_rtt = rng.uniform(12, 37)
    base_loss = rng.uniform(.03, .45)
    congestion = profile == "congestion" or (profile == "healthy" and rng.random() < .25)
    rows = []
    for step in range(STEPS):
        progress = max(0, (step - (onset - ramp)) / ramp)
        if failure:
            pressure = 0.0 if abrupt else min(1, progress) * strength
        elif congestion:
            # Some congestion resembles a fault precursor, then recedes without failure.
            pressure = strength * max(0, 1 - abs(step - onset) / ramp)
        else:
            pressure = rng.uniform(0, .06)
        down = failure and step >= onset
        scenario = profile if down else ("congestion" if pressure > .36 else "normal")
        record = simulator.sample(scenario, f"trajectory/{seed}/{step}")
        if not down:
            latency = base_rtt + 122 * pressure + rng.gauss(0, 9)
            loss = base_loss + 7.0 * pressure**1.55 + rng.gauss(0, .34)
            record.update(latency_ms=round(max(1.0, latency), 2),
                          packet_loss_pct=round(max(0.0, min(100.0, loss)), 3))
        record.update(simulation_step=step, elapsed_seconds=(step + 1) * WINDOW_SECONDS,
                      trajectory_id=f"forecast-v1/{seed}/{profile}")
        rows.append(record)
    return rows


def trajectory(seed, profile):
    """Public laboratory profiles always use the documented progression."""
    return collect(seed, profile)


def portal_down(row):
    # The exam/records server depends on the primary route in the monitored baseline.
    for name in ("link_up", "server_up"):
        if type(row.get(name)) is not bool:
            raise ValueError("Missing a required primary-link or server availability observation.")
    return not (row["link_up"] and row["server_up"])


def future_target(rows, index, horizon_steps):
    """Offline label only. Right-censored and already-down windows have no target."""
    if index + horizon_steps >= len(rows) or portal_down(rows[index]):
        return None
    return int(any(portal_down(r) for r in rows[index + 1:index + horizon_steps + 1]))


HISTORY = 4
FEATURES = ("latency_mean_ms", "latency_trend_ms_per_step",
            "loss_mean_pct", "loss_trend_pct_per_step")
UNITS = ("ms", "ms / 10 s", "%", "percentage points / 10 s")


def extract(history):
    if len(history) < HISTORY:
        raise ValueError("Collect four consecutive 10-second windows in one lab run.")
    window = history[-HISTORY:]
    run = window[0].get("trajectory_id")
    step = window[0].get("simulation_step")
    if not run or type(step) is not int or step < 0:
        raise ValueError("A timed lab trajectory is required for forecasting.")
    latencies, losses = [], []
    for offset, row in enumerate(window):
        if (row.get("trajectory_id") != run or row.get("simulation_step") != step + offset
                or row.get("window_seconds") != WINDOW_SECONDS or row.get("service_id") != "exam"):
            raise ValueError("The history contains a gap or a different trajectory/service.")
        if portal_down(row):
            raise ValueError("Four consecutive available-service windows are required after a fault.")
        latency, loss = row.get("latency_ms"), row.get("packet_loss_pct")
        if any(type(x) not in (int, float) or not math.isfinite(x) for x in (latency, loss)):
            raise ValueError("Required latency or loss telemetry is missing or non-finite.")
        if not 0 <= loss <= 100 or not 0 <= latency <= 60000:
            raise ValueError("Latency or loss is outside the accepted physical range.")
        latencies.append(latency)
        losses.append(loss)
    # Slope of ordinary least squares through four equally spaced points.
    def summary(values):
        return sum(values) / HISTORY, sum((i - 1.5) * v for i, v in enumerate(values)) / 5
    return dict(zip(FEATURES, (*summary(latencies), *summary(losses)), strict=True))
