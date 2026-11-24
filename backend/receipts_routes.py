"""Administrator-only evidence acquisition and semantic audit endpoints."""
from datetime import datetime, timezone
import json
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from . import mirror, receipts, recovery, recovery_graph
from .db import transaction, utc_stamp
from .http_security import RecordId


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


Service = Annotated[str, Field(min_length=1, max_length=64)]
Hash = Annotated[str, Field(pattern="^[a-f0-9]{64}$")]


class Probe(Input):
    attempt_id: UUID
    service_id: Service


class ClientRecord(Probe):
    client_at: AwareDatetime | None = None


class Sync(Input):
    records: list[ClientRecord] = Field(min_length=1, max_length=100)


class Audit(Input):
    observation_id: RecordId
    transformation: Literal["row_order", "display_alias", "topology_relabel"] = "topology_relabel"
    seed: int = Field(default=17, ge=0, le=2147483647)
    expected_model: Hash | None = None
    expected_policy: Hash | None = None


def build_router(connection, administrator):
    router = APIRouter(prefix="/api")

    @router.post("/ghost/probe")
    def probe(data: Probe, db=Depends(connection), uid=Depends(administrator)):
        now = datetime.now(timezone.utc)
        with transaction(db, write=True):
            receipts.prune(db, now)
            created = receipts.write(db, attempt_id=str(data.attempt_id), service_id=data.service_id,
                                     uid=uid, side="server", now=now)
        return {"attempt_id": str(data.attempt_id), "received": True, "new": created}

    @router.post("/ghost/sync")
    def sync(data: Sync, db=Depends(connection), uid=Depends(administrator)):
        now = datetime.now(timezone.utc)
        accepted = []
        with transaction(db, write=True):
            receipts.prune(db, now)
            for record in data.records:
                attempt_id = str(record.attempt_id)
                receipts.write(db, attempt_id=attempt_id, service_id=record.service_id, uid=uid,
                               side="client", client_at=utc_stamp(record.client_at) if record.client_at else None,
                               now=now)
                accepted.append(attempt_id)
        return {"accepted": accepted}

    @router.get("/ghost/summary")
    def ghost(service_id: str | None = Query(default=None, max_length=64),
              db=Depends(connection), uid=Depends(administrator)):
        now = datetime.now(timezone.utc)
        with transaction(db, write=True):
            if service_id and not db.execute("SELECT 1 FROM services WHERE id=?", (service_id,)).fetchone():
                raise HTTPException(404, "Unknown campus service.")
            receipts.prune(db, now)
            return receipts.summary(db, service_id, now=now)

    @router.post("/same-net/audit")
    def certify(data: Audit, db=Depends(connection), uid=Depends(administrator)):
        with transaction(db, write=True):
            row = db.execute("SELECT id,payload FROM observations WHERE id=?", (data.observation_id,)).fetchone()
            if row is None:
                raise HTTPException(404, "No matching observation.")
            obs = {**json.loads(row["payload"]), "id": row["id"]}
            state, _ = recovery_graph.snapshot(db, obs)
            case = db.execute("SELECT incident_id FROM incident_observations WHERE observation_id=?",
                              (row["id"],)).fetchone()
            past = recovery._past_outcomes(db, row["id"], case["incident_id"] if case else None)
            cert = mirror.audit(obs, state, data.transformation, data.seed, history=past,
                                expected_policy=data.expected_policy, expected_model=data.expected_model)
            return mirror.persist(db, cert, uid)

    @router.get("/same-net/history")
    def audit_history(db=Depends(connection), uid=Depends(administrator)):
        rows = db.execute(
            """SELECT certificate_id,observation_id,outcome,transformation,created_at
               FROM same_net_certificates ORDER BY created_at DESC,certificate_id LIMIT 50"""
        )
        return {"certificates": [dict(row) for row in rows]}

    @router.get("/same-net/certificates/{certificate_id}")
    def certificate(certificate_id: str, db=Depends(connection), uid=Depends(administrator)):
        row = db.execute("SELECT data FROM same_net_certificates WHERE certificate_id=?", (certificate_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "Certificate was not found.")
        return json.loads(row["data"])

    @router.post("/same-net/certificates/{certificate_id}/replay")
    def replay(certificate_id: str, db=Depends(connection), uid=Depends(administrator)):
        with transaction(db, write=True):
            row = db.execute(
                """SELECT c.data,o.payload,o.id FROM same_net_certificates c JOIN observations o
                   ON o.id=c.observation_id WHERE c.certificate_id=?""", (certificate_id,),
            ).fetchone()
            if row is None:
                raise HTTPException(404, "Certificate was not found.")
            saved = json.loads(row["data"])
            obs = {**json.loads(row["payload"]), "id": row["id"]}
            state, _ = recovery_graph.snapshot(db, obs)
            fresh = mirror.audit(obs, state, saved["transformation"], saved["seed"],
                                 history=saved["history_context"], expected_model=saved["model_sha256"],
                                 expected_policy=saved["policy_version"])
            mirror.persist(db, fresh, uid)
            return {"identical": fresh["certificate_id"] == certificate_id, "certificate": fresh}

    return router
