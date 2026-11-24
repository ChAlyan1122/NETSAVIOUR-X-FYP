"""UAR over minimal, authenticated client claims and independently stamped local requests."""
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException

from .db import utc_stamp
from .policy import RULES


RETENTION_DAYS = 7
FUTURE_TOLERANCE = timedelta(minutes=10)
MAX_ACTIVE = 20000
CATEGORIES = ("matched", "client_only", "server_only", "incomplete")


def cutoff(now):
    return utc_stamp(now - timedelta(days=RETENTION_DAYS))


def prune(db, now):
    db.execute("DELETE FROM ghost_attempts WHERE first_seen_at<?", (cutoff(now),))


def write(db, *, attempt_id, service_id, uid, side, client_at=None, now=None):
    """Caller holds a write transaction for retention, service identity and duplicate checks."""
    now = now or datetime.now(timezone.utc)
    stamp = utc_stamp(now)
    if side not in {"server", "client"}:
        raise ValueError("Unknown receipt origin")
    if not db.execute("SELECT 1 FROM services WHERE id=?", (service_id,)).fetchone():
        raise HTTPException(422, "Unknown campus service.")
    existing = db.execute("SELECT * FROM ghost_attempts WHERE attempt_id=?", (attempt_id,)).fetchone()
    if existing and (existing["service_id"] != service_id or existing["actor_id"] != uid):
        raise HTTPException(409, "Attempt identifier already belongs to another receipt scope.")
    if existing and side == "client" and existing["client_seen_at"] is not None:
        if existing["client_at"] != client_at:
            raise HTTPException(409, "Synchronized client evidence is immutable.")
        return False
    if existing and side == "server" and existing["server_at"] is not None:
        return False
    if not existing and db.execute("SELECT COUNT(*) FROM ghost_attempts").fetchone()[0] >= MAX_ACTIVE:
        raise HTTPException(429, "Receipt storage is full within the retention period.")
    if side == "client":
        db.execute(
            """INSERT INTO ghost_attempts(attempt_id,service_id,actor_id,first_seen_at,client_seen_at,client_at)
               VALUES(?,?,?,?,?,?) ON CONFLICT(attempt_id) DO UPDATE SET
               client_seen_at=excluded.client_seen_at,client_at=excluded.client_at""",
            (attempt_id, service_id, uid, stamp, stamp, client_at),
        )
    else:
        db.execute(
            """INSERT INTO ghost_attempts(attempt_id,service_id,actor_id,first_seen_at,server_at)
               VALUES(?,?,?,?,?) ON CONFLICT(attempt_id) DO UPDATE SET server_at=excluded.server_at""",
            (attempt_id, service_id, uid, stamp, stamp),
        )
    return True


def classify(row):
    if row["client_seen_at"] is None:
        return "server_only", "Server received a lab request. Client journal has not synchronized."
    if row["client_at"] is None:
        return "incomplete", "Client timestamp missing. Scope and UUID remain available."
    # Join by UUID and service. A clock outside the supported envelope is exposed.
    delta = datetime.fromisoformat(row["client_at"]) - datetime.fromisoformat(row["client_seen_at"])
    if delta > FUTURE_TOLERANCE or delta < -timedelta(days=RETENTION_DAYS):
        return "incomplete", "Client timestamp falls outside the supported clock/retention envelope."
    if row["server_at"] is None:
        return "client_only", "Client recorded intent. The server has no matching lab receipt yet."
    return "matched", "Same attempt UUID and service at the client and server."


def summary(db, service_id=None, *, now=None):
    """Read-only so an assurance ticket can capture this evidence in its transaction."""
    now = now or datetime.now(timezone.utc)
    query = """SELECT a.*, s.criticality FROM ghost_attempts a JOIN services s ON s.id=a.service_id
               WHERE a.first_seen_at>=?"""
    args = [cutoff(now)]
    if service_id is not None:
        query += " AND a.service_id=?"
        args.append(service_id)
    rows = db.execute(query + " ORDER BY a.first_seen_at DESC,a.attempt_id", args)
    counts = dict.fromkeys(CATEGORIES, 0)
    samples = []
    debt = 0
    server_receipts = 0
    for row in rows:
        category, note = classify(row)
        counts[category] += 1
        server_receipts += int(row["server_at"] is not None)
        if category == "client_only":
            debt += RULES["criticality"][row["criticality"]]
        if len(samples) < 40:
            samples.append({
                **{key: row[key] for key in ("attempt_id","service_id","client_at","server_at","first_seen_at")},
                "category": category, "quality_note": note,
            })
    return {
        "counts": counts, "intent_debt": debt, "estimated_invisible_demand": None,
        "server_receipts": server_receipts,
        "latest": samples, "service_id": service_id, "weights": RULES["criticality"],
        "retention_days": RETENTION_DAYS, "weight_policy": RULES["version"],
        "source": "Voluntary browser journal and authenticated localhost lab endpoint",
        "interpretation": "Intent debt weights unresolved client claims by current service criticality. "
                          "Delivery location and unseen demand without client evidence are unknown.",
    }
