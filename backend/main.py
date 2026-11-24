"""Run from the repository root: python -m uvicorn backend.main:app --host 127.0.0.1."""
from contextlib import asynccontextmanager
from datetime import datetime
from html import escape
import logging
import sqlite3
from typing import Any, Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import auth, campus, recovery
from .db import ROOT, connect, initialize, transaction, utc_stamp
from .http_security import BrowserBoundary, MAX_RECORD_ID, RecordId
from .ml.engine import load_report, predict
from .ml.forecast import explain_security, load_forecast_report
from .policy import PRIORITY_CRITICALITY


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Credentials(Input):
    username: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: str = Field(min_length=1, max_length=128)


class Setup(Credentials):
    password: str = Field(min_length=12, max_length=128)


class Event(Input):
    name: str = Field(min_length=1, max_length=100)
    start_at: datetime
    end_at: datetime
    expected_devices: int = Field(ge=1, le=100000, strict=True)
    expected_behavior: Literal["normal", "elevated"]
    critical_service: str = Field(min_length=1, max_length=40)
    priority: int = Field(ge=1, le=3, strict=True)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value):
        if not value.strip():
            raise ValueError("A name is required.")
        return value.strip()

    @model_validator(mode="after")
    def interval(self):
        if any(t.utcoffset() is None for t in (self.start_at, self.end_at)):
            raise ValueError("Include a UTC offset on both event timestamps.")
        if self.end_at <= self.start_at:
            raise ValueError("End time must be after start time.")
        return self


class Scenario(Input):
    scenario: Literal["normal", "exam_load", "suspicious", "exam_suspicious", "link_failure",
                      "ambiguous", "congestion", "device_offline", "server_down"]


class Features(Input):
    features: dict[str, Any]


class Review(Input):
    status: Literal["open", "investigating", "resolved"]
    action: str = Field(min_length=1, max_length=1000)
    result: str = Field(default="", max_length=1000)

    @model_validator(mode="after")
    def check_text(self):
        if not self.action.strip():
            raise ValueError("Describe the administrator action.")
        if self.status == "resolved" and not self.result.strip():
            raise ValueError("Describe the recovery result before resolving the case.")
        return self


class Priority(Input):
    priority: int | None = Field(default=None, ge=1, le=3, strict=True)
    criticality: Literal["critical","high","medium","low"] | None = None

    @model_validator(mode="after")
    def one_setting(self):
        if (self.priority is None) == (self.criticality is None):
            raise ValueError("Supply exactly one of priority or criticality.")
        return self


class Lab(Input):
    profile: Literal["link_failure","server_down","healthy","congestion"]
    seed: int = Field(default=42, ge=0, le=2**31-1, strict=True)
    horizon_seconds: Literal[30,60] = 30


class Advance(Input):
    steps: int = Field(default=1, ge=1, le=24, strict=True)
    expected_step: int | None = Field(default=None,ge=0,strict=True)


class RecoveryEvaluation(Input):
    observation_id: RecordId = Field(strict=True)


class RecoveryChoice(Input):
    action: str = Field(min_length=1,max_length=48)


class Preview(Input):
    observation_id: RecordId = Field(strict=True)
    action: Literal["backup_path"]


def connection(request: Request):
    db = connect(request.app.state.db_path)
    try:
        yield db
    finally:
        db.close()


def administrator(request: Request, db=Depends(connection)):
    uid = auth.user_id(request, db)
    if uid is None:
        raise HTTPException(401, "Sign in to access campus records.")
    return uid


def create_app(db_path=None):
    @asynccontextmanager
    async def lifespan(app):
        app.state.db_path = initialize(db_path)
        logging.getLogger("uvicorn.error").info("Campus telemetry simulator initialized")
        yield

    app = FastAPI(title="NETSAVIOUR X · SENTRAVYON", version="3.0.0", lifespan=lifespan,
                  docs_url=None, redoc_url=None)
    app.add_middleware(BrowserBoundary)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @app.get("/docs", include_in_schema=False, response_class=HTMLResponse)
    @app.get("/redoc", include_in_schema=False, response_class=HTMLResponse)
    def offline_reference():
        rows = "".join(
            f"<tr><td>{escape(method.upper())}</td><td><code>{escape(path)}</code></td>"
            f"<td>{escape(operation.get('summary', ''))}</td></tr>"
            for path, methods in app.openapi()["paths"].items()
            for method, operation in methods.items()
        )
        return ("<!doctype html><html lang=en><meta charset=utf-8>"
                "<meta name=viewport content='width=device-width, initial-scale=1'>"
                "<title>SENTRAVYON API reference</title><main><h1>SENTRAVYON API reference</h1>"
                "<p><a href='/'>Open dashboard</a> · <a href='/openapi.json'>OpenAPI schemas</a></p>"
                "<table><thead><tr><th>Method</th><th>Path</th><th>Operation</th></tr></thead>"
                f"<tbody>{rows}</tbody></table></main></html>")

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, error):
        # Never echo supplied credentials or other payload values in an error.
        problems = []
        for issue in error.errors():
            if issue["type"] == "extra_forbidden":
                problems.append("Unexpected fields are not accepted.")
            else:
                # Deeper locations can contain client-chosen dictionary keys.
                field = issue["loc"][1:2]
                label = f"{field[0]} " if field and isinstance(field[0], str) else ""
                problems.append(label + issue["msg"])
        return JSONResponse({"detail": " | ".join(dict.fromkeys(problems))}, status_code=422)

    @app.exception_handler(sqlite3.OperationalError)
    async def storage_error(request, error):
        logging.getLogger("uvicorn.error").error("SQLite operation failed: %s", error)
        return JSONResponse({"detail": "Storage is unavailable. Check the runtime folder and retry."}, status_code=503)

    @app.get("/api/status")
    def status(request: Request, db=Depends(connection)):
        return {"setup_required": db.execute("SELECT 1 FROM users LIMIT 1").fetchone() is None,
                "authenticated": auth.user_id(request, db) is not None}

    @app.post("/api/setup", status_code=201)
    def setup(data: Setup, response: Response, db=Depends(connection)):
        auth.setup(db, response, data.username, data.password)
        return {"authenticated": True}

    @app.post("/api/login")
    def login(data: Credentials, response: Response, db=Depends(connection)):
        auth.login(db, response, data.username, data.password)
        return {"authenticated": True}

    @app.post("/api/logout")
    def logout(request: Request, response: Response, db=Depends(connection)):
        auth.logout(db, request, response)
        return {"authenticated": False}

    @app.get("/api/dashboard")
    def dashboard(db=Depends(connection), uid=Depends(administrator)):
        return campus.dashboard(db)

    @app.post("/api/simulate", status_code=201)
    def simulate(data: Scenario, db=Depends(connection), uid=Depends(administrator)):
        return campus.observe(db, data.scenario)

    @app.get("/api/observations")
    def observations(before_id: int = Query(2**63 - 1, ge=1, le=2**63 - 1),
                     limit: int = Query(100, ge=1, le=500), db=Depends(connection), uid=Depends(administrator)):
        return {"observations": campus.observation_page(db, before_id, limit)}

    @app.post("/api/events", status_code=201)
    def create_event(data: Event, db=Depends(connection), uid=Depends(administrator)):
        values = data.model_dump()
        values.update(start_at=utc_stamp(data.start_at), end_at=utc_stamp(data.end_at))
        with transaction(db, write=True):
            if not db.execute("SELECT 1 FROM services WHERE id=?", (data.critical_service,)).fetchone():
                raise HTTPException(422, "Choose a campus service.")
            eid = db.execute(
                """INSERT INTO events(name,start_at,end_at,expected_devices,expected_behavior,critical_service,priority)
                   VALUES(:name,:start_at,:end_at,:expected_devices,:expected_behavior,:critical_service,:priority)""",
                values,
            ).lastrowid
        return {"id": eid, **values}

    @app.post("/api/predict")
    def prediction(data: Features, uid=Depends(administrator)):
        return {**predict(data.features), "security_explanation":explain_security(data.features)}

    @app.patch("/api/services/{service_id}")
    def change_priority(service_id: str, data: Priority, db=Depends(connection), uid=Depends(administrator)):
        criticality = data.criticality or PRIORITY_CRITICALITY[data.priority]
        number = data.priority or {"critical":1,"high":2,"medium":2,"low":3}[criticality]
        with transaction(db, write=True):
            if db.execute("UPDATE services SET priority=?,criticality=? WHERE id=?", (number,criticality,service_id)).rowcount == 0:
                raise HTTPException(404, "Service not found.")
        return {"id":service_id, "priority":number, "criticality":criticality}

    @app.post("/api/incidents/{case_id}/review")
    def review(case_id: RecordId, data: Review, db=Depends(connection), uid=Depends(administrator)):
        with transaction(db, write=True):
            campus.require_row(db, "SELECT id FROM incidents WHERE id=?", (case_id,))
            values = (data.status, data.action.strip(), data.result.strip())
            db.execute("UPDATE incidents SET status=?,action=?,result=? WHERE id=?", (*values, case_id))
            db.execute(
                "INSERT INTO incident_actions(incident_id,user_id,timestamp,status,action,result) VALUES(?,?,?,?,?,?)",
                (case_id, uid, utc_stamp(), *values),
            )
            return dict(db.execute("SELECT * FROM incidents WHERE id=?", (case_id,)).fetchone())

    @app.get("/api/incidents/{case_id}/similar")
    def similar(case_id: RecordId, db=Depends(connection), uid=Depends(administrator)):
        return campus.similar(db, case_id)

    @app.get("/api/incidents/{case_id}/history")
    def incident_history(case_id: RecordId, db=Depends(connection), uid=Depends(administrator)):
        case = dict(campus.require_row(db, "SELECT * FROM incidents WHERE id=?", (case_id,)))
        obs = campus.observation_page(db, (case["last_observation_id"] or case["observation_id"]) + 1, 1)[0]
        actions = [dict(r) for r in db.execute(
            "SELECT timestamp,status,action,result FROM incident_actions WHERE incident_id=? ORDER BY id", (case_id,)
        )]
        evidence = [dict(row) for row in db.execute(
            """SELECT o.id,o.timestamp,json_extract(o.payload,'$.assessment.classification') AS classification,
                      coalesce(json_extract(o.payload,'$.incident_disposition'),
                               json_extract(o.payload,'$.assessment.classification')) AS incident_disposition
               FROM incident_observations m JOIN observations o ON o.id=m.observation_id
               WHERE m.incident_id=? ORDER BY o.id""",(case_id,))]
        return {"incident":case, "observation":obs, "actions":actions, "evidence":evidence,
                "recoveries":recovery.history(db,case_id)}

    @app.post("/api/lab/runs", status_code=201)
    def start_lab(data: Lab, db=Depends(connection), uid=Depends(administrator)):
        return campus.start_lab(db,data.profile,data.seed,data.horizon_seconds,uid)

    @app.post("/api/lab/runs/{run_id}/advance")
    def advance_lab(run_id: RecordId, data:Advance, db=Depends(connection), uid=Depends(administrator)):
        return campus.advance_lab(db,run_id,data.steps,data.expected_step)

    @app.get("/api/lab/runs/{run_id}/observations")
    def lab_observations(run_id: RecordId, db=Depends(connection), uid=Depends(administrator)):
        return {"observations": campus.lab_observations(db, run_id)}

    @app.post("/api/recovery/evaluate",status_code=201)
    def evaluate_recovery(data:RecoveryEvaluation, db=Depends(connection), uid=Depends(administrator)):
        return recovery.evaluate(db,data.observation_id,uid,assurance_settings=(3, 0.5))

    @app.post("/api/recovery/{run_id}/approve")
    def approve_recovery(run_id: RecordId, data:RecoveryChoice, db=Depends(connection), uid=Depends(administrator)):
        return recovery.approve(db,run_id,data.action,uid,require_assurance=True)

    @app.post("/api/recovery/{run_id}/execute")
    def execute_recovery(run_id: RecordId, db=Depends(connection), uid=Depends(administrator)):
        return recovery.execute(db,run_id,uid,require_assurance=True)

    @app.post("/api/recovery/{run_id}/rollback")
    def rollback_recovery(run_id: RecordId, db=Depends(connection), uid=Depends(administrator)):
        return recovery.rollback(db,run_id,uid)

    @app.get("/api/recovery/history")
    def recovery_history(incident_id:int | None=Query(default=None,gt=0,le=MAX_RECORD_ID), db=Depends(connection), uid=Depends(administrator)):
        return {"runs":recovery.history(db,incident_id)}

    @app.get("/api/reports/advanced")
    def advanced_report(uid=Depends(administrator)):
        studies = {}
        for name,reader in (("forecast",load_forecast_report),("recovery",recovery.load_recovery_report)):
            try:
                studies[name] = reader()
            except (OSError,ValueError,KeyError):
                studies[name] = {"status":"unavailable","reason":f"Rebuild the {name} study artifacts."}
        return studies

    @app.post("/api/twin/preview", status_code=201)
    def twin_preview(data: Preview, db=Depends(connection), uid=Depends(administrator)):
        return campus.preview(db, data.observation_id)

    @app.post("/api/twin/{experiment_id}/approve")
    def twin_approve(experiment_id: RecordId, db=Depends(connection), uid=Depends(administrator)):
        return campus.approve(db, experiment_id, uid)

    @app.get("/api/reports")
    def report(uid=Depends(administrator)):
        try:
            return load_report()
        except (OSError, ValueError):
            raise HTTPException(503, "Evaluation unavailable. Run python -m backend.ml.train and retry.")

    from .assurance_routes import build_router as assurance_router
    from .receipts_routes import build_router as receipts_router
    app.include_router(assurance_router(connection, administrator))
    app.include_router(receipts_router(connection, administrator))
    dist = ROOT / "frontend" / "dist"
    if (dist / "index.html").is_file():
        app.mount("/", StaticFiles(directory=dist, html=True), name="dashboard")
    return app


app = create_app()
