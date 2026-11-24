"""Authenticated endpoints for the campus research edition."""
from datetime import datetime
import os
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from . import edition_study, recovery, reliability
from .http_security import RecordId


class Form(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Evaluation(Form):
    observation_id: RecordId = Field(strict=True)
    budget: int = Field(default=3, ge=0, le=5, strict=True)
    minimum_survivability: float = Field(default=.5, ge=0, le=1, allow_inf_nan=False)


class Flow(Form):
    service_id: str = Field(min_length=1,max_length=40)
    observed_at: datetime
    source: Literal["authorized_flow_summary","encrypted_flow_summary"]
    features: dict[str,Annotated[float,Field(strict=True,allow_inf_nan=False)]] = Field(min_length=4,max_length=4)


class Label(Form):
    label: Literal["ordinary","suspicious"]


class TextReview(Form):
    text: str = Field(min_length=1,max_length=3000)


class StudyMode(Form):
    reduced: bool = True


def build_router(connection, administrator):
    router = APIRouter(prefix="/api/assurance", tags=["SENTRAVYON"])

    @router.post("/evaluate", status_code=201)
    def evaluate(form:Evaluation, db=Depends(connection), uid=Depends(administrator)):
        return recovery.evaluate(db,form.observation_id,uid,(form.budget,form.minimum_survivability))

    @router.get("/history")
    def history(db=Depends(connection), uid=Depends(administrator)):
        rows = db.execute("""SELECT r.* FROM recovery_runs r JOIN assurance_decisions d ON d.run_id=r.id
                             ORDER BY r.id DESC LIMIT 25""")
        return {"runs":[recovery._view(db,r) for r in rows]}

    @router.get("/reliability")
    def reliability_report(db=Depends(connection), uid=Depends(administrator)):
        return reliability.dashboard(db)

    @router.post("/flows", status_code=201)
    def flow(form:Flow, db=Depends(connection), uid=Depends(administrator)):
        return reliability.submit(db,form)

    @router.post("/flows/{flow_id}/label")
    def label(flow_id: RecordId, form:Label, db=Depends(connection), uid=Depends(administrator)):
        return reliability.label(db,flow_id,form.label,uid)

    @router.post("/message-review")
    def message_review(form:TextReview, uid=Depends(administrator)):
        if os.getenv("SENTRAVYON_MESSAGE_REVIEW","0") != "1":
            raise HTTPException(409,"Optional voluntary message review is disabled.")
        terms = {
            "Credential request":["otp","password","pin code","پاس ورڈ","او ٹی پی"],
            "Payment or transfer":["send money","transfer pais","paisa bhej","paise bhej","پیسے بھیج","رقم بھیج"],
            "Time pressure":["urgent","foran","fori","immediately","فوری","فوراً"],
            "Promised reward":["prize","inaam","انعام","lottery"],
        }
        import re
        content = form.text.casefold()
        cues = [name for name,items in terms.items()
                if any(re.search(r"(?<!\w)"+re.escape(term)+r"(?!\w)", content) for term in items)]
        return {"state":"review" if cues else "no_configured_cues","cues":cues,
                "reason":"Local phrase indicators only. Verify the sender independently.",
                "stored":False,"version":"voluntary-phrases-1"}

    @router.get("/studies")
    def studies(uid=Depends(administrator)):
        return edition_study.shipped()

    @router.post("/study-jobs", status_code=202)
    def study_job(form:StudyMode, db=Depends(connection), uid=Depends(administrator)):
        return edition_study.start_job(db,uid,form.reduced)

    @router.get("/study-jobs/latest")
    def latest_job(db=Depends(connection), uid=Depends(administrator)):
        row = db.execute("SELECT id FROM research_jobs WHERE actor_id=? ORDER BY id DESC LIMIT 1", (uid,)).fetchone()
        return {"job": edition_study.job(db, row["id"]) if row else None}

    @router.get("/study-jobs/{job_id}")
    def job(job_id: RecordId, db=Depends(connection), uid=Depends(administrator)):
        return edition_study.job(db,job_id)

    @router.post("/study-jobs/{job_id}/cancel")
    def cancel(job_id: RecordId, db=Depends(connection), uid=Depends(administrator)):
        return edition_study.cancel(db,job_id)

    return router
