"""Rank hypotheses from recorded topology and telemetry; scores are evidence points."""
from .simulator import reachable_nodes


def client_paths(devices, links, services):
    clients = [d for d in devices if d["role"] in {"student", "teacher", "administrator"}]
    paths = set()
    for client in clients:
        reached = reachable_nodes(devices, links, origin=client["id"])
        paths.update((client["id"], s["id"]) for s in services if s["endpoint"] in reached)
    return clients, paths


def diagnose(record, topology):
    devices, links, services = (topology[key] for key in ("devices","links","services"))
    clients, current = client_paths(devices, links, services)
    lost = {(c["id"], s["id"]) for c in clients for s in services} - current
    fractions = {s["id"]: sum(sid == s["id"] for _, sid in lost)/max(len(clients),1) for s in services}
    affected_services = sorted({sid for _, sid in lost} | {s["id"] for s in services if s["status"]=="degraded"})
    affected_devices = sorted({cid for cid, _ in lost} | {d["id"] for d in devices if d["status"]=="offline"})
    candidates = []

    def add(component, cause, score, evidence, check, actions):
        candidates.append(dict(component=component, cause=cause, score=score, evidence=evidence,
                               check=check, actions=actions))

    for device in devices:
        if device["status"] != "offline":
            continue
        restored = [{**d, "status":"online"} if d["id"]==device["id"] else d for d in devices]
        _, simulated = client_paths(restored, links, services)
        dependencies = [s["name"] for s in services if s["endpoint"]==device["id"]]
        evidence = [f"{device['name']} is offline in the recorded snapshot.",
                    f"Restoring this node alone reconnects {len(simulated-current)} client/service pairs."]
        if dependencies:
            evidence.append("Hosted services: " + ", ".join(dependencies))
        add(device["id"], "Endpoint unavailable", 60 + min(30,5*len(simulated-current)) + 5*bool(dependencies),
            evidence, "Verify virtual node availability and directly attached links.",
            ["Inspect endpoint", "Compare available recovery trials"])
    for link in links:
        if link["status"] != "down":
            continue
        restored = [{**edge,"status":"up"} if edge["id"]==link["id"] else edge for edge in links]
        _, simulated = client_paths(devices, restored, services)
        gain = len(simulated-current)
        add(link["id"], "Virtual link interruption", 48 + min(42,7*gain),
            [f"{link['source']} to {link['target']} is down.", f"Restoring only this edge reconnects {gain} client/service pairs."],
            "Check both virtual link endpoints and compare the backup route.", ["Compare link restoration and alternate path"])
    if record["prediction"]["label"]=="suspicious":
        add("flow_sensor","Suspicious flow pattern",72,[record["prediction"]["reason"],
            f"Failed connection fraction {record['features']['failed_ratio']:.3f} across {record['connection_count']} connections."],
            "Corroborate against authorized service logs and review the model explanation.",["Investigate","Defer network changes"])
    impaired = record["latency_ms"] is not None and (record["latency_ms"]>=100 or record["packet_loss_pct"]>=2)
    if impaired:
        evidence = [f"Latency {record['latency_ms']} ms and loss {record['packet_loss_pct']}%.",
                    f"Observed traffic {record['traffic_mbps']} Mbps; {len(current)} client/service paths reachable."]
        add("shared_path","Queueing along a shared path",40+12*bool(record["packet_loss_pct"]>=2),
            evidence,"Compare utilization and loss on both sides of the access uplink.",["Inspect shared path"])
        add("server","Application-side pressure",35,evidence[:1]+["CPU and application timing are unavailable."],
            "Compare independent application response times on the same virtual path.",["Inspect server"])
    if record["assessment"]["classification"]=="unexplained_load":
        add("service_load","Unscheduled demand",35,[f"{record['features']['flows_per_sec']} flows/s.",
            "No scheduled elevated-load match for this window."],"Verify service activity with its owner.",["Verify calendar","Observe"])
    if record["fault_forecast"].get("risk_level")=="high" and not candidates:
        add("service_path","Emerging service impairment",25,
            ["The temporal model flagged elevated future risk.", "No failed physical component established."],
            "Watch subsequent link, latency and availability readings.",["Observe"])
    return {"affected_devices":affected_devices, "affected_services":affected_services,
            "causes":sorted(candidates,key=lambda c:(-c["score"],c["component"])), "event_names":record["event_names"],
            "unreachable_fraction":fractions, "ranking_method":"Evidence points from availability, graph counterfactuals and flow indicators; ties remain uncertain."}
