"""Seeded telemetry at a simulated campus edge. No socket, probe, or network-change code."""
from collections import deque
import random

from .ml.engine import WINDOW_SECONDS


def sample(scenario, sequence):
    rng = random.Random(f"netsaviour-campus-v1/{scenario}/{sequence}")
    busy = scenario in {"exam_load", "exam_suspicious", "congestion", "ambiguous"}
    suspect = scenario in {"suspicious", "exam_suspicious"}
    faulty = scenario in {"device_offline", "link_failure", "server_down", "congestion", "ambiguous"}
    flows = rng.randint(175, 245) if busy else rng.randint(35, 76)
    features = {
        "flows_per_sec": flows,
        "failed_ratio": round(rng.uniform(.018, .057), 4),
        "unique_destinations": rng.randint(8, 17),
        "mean_bytes_per_flow": rng.randint(780, 1310),
    }
    if suspect:
        features.update(
            flows_per_sec=rng.randint(185, 235) if busy else rng.randint(100, 160),
            failed_ratio=round(rng.uniform(.41, .54), 4),
            unique_destinations=rng.randint(65, 83), mean_bytes_per_flow=rng.randint(245, 360),
        )
    elif faulty:
        features["failed_ratio"] = round(rng.uniform(.071, .12), 4)
    link_up = scenario != "link_failure"
    server_up = scenario != "server_down"
    device_up = scenario != "device_offline"
    latency, loss = round(rng.uniform(12, 31), 1), round(rng.uniform(0, .35), 2)
    if scenario in {"ambiguous", "congestion"}:
        latency, loss = round(rng.uniform(109, 210), 1), round(rng.uniform(2.3, 6.8), 2)
    if not all([link_up, server_up, device_up]):
        latency, loss = None, 100.0  # No successful probe RTT exists.
    return {
        "scenario": scenario, "source": "simulated", "window_seconds": WINDOW_SECONDS,
        "service_id": "exam", "device_count": rng.randint(136, 159) if busy else rng.randint(18, 42),
        "latency_ms": latency, "packet_loss_pct": loss, "link_up": link_up,
        "server_up": server_up, "device_up": device_up, "features": features,
        "connection_count": features["flows_per_sec"] * WINDOW_SECONDS,
        "traffic_mbps": round(features["flows_per_sec"] * features["mean_bytes_per_flow"] * 8 / 1e6, 3),
    }


def reachable_nodes(devices, links, origin="access"):
    """Graph reachability from the campus access switch over enabled links."""
    active = {d["id"] for d in devices if d["status"] == "online"}
    reached = {origin} & active
    pending = deque(reached)
    adjacency = {node: set() for node in active}
    for link in links:
        a, b = link["source"], link["target"]
        if link["status"] == "up" and a in active and b in active:
            adjacency[a].add(b)
            adjacency[b].add(a)
    while pending:
        current = pending.popleft()
        for node in adjacency[current] - reached:
            reached.add(node)
            pending.append(node)
    return reached


def topology(db, obs, backup=False):
    devices = [dict(row) for row in db.execute("SELECT * FROM devices ORDER BY rowid")]
    links = [dict(row) for row in db.execute("SELECT * FROM links ORDER BY rowid")]
    services = [dict(row) for row in db.execute("SELECT * FROM services ORDER BY priority,id")]
    for device in devices:
        available = obs and not (
            (device["id"] == "server" and not obs["server_up"])
            or (device["id"] == "student" and not obs["device_up"])
        )
        device["status"] = ("online" if available else "offline") if obs else "unknown"
    for link in links:
        if not obs:
            link["status"] = "unknown"
        elif link["is_backup"]:
            link["status"] = "up" if backup else "standby"
        elif (link["id"] == "primary" and not obs["link_up"]) or (link["id"] == "lab" and not obs["device_up"]):
            link["status"] = "down"
        else:
            link["status"] = "up"
    reached = reachable_nodes(devices, links)
    for service in services:
        if not obs:
            service["status"] = "unknown"
        elif service["endpoint"] not in reached:
            service["status"] = "offline"
        elif obs["latency_ms"] is not None and (obs["latency_ms"] >= 100 or obs["packet_loss_pct"] >= 2):
            service["status"] = "degraded"
        else:
            service["status"] = "available"
    return devices, links, services
