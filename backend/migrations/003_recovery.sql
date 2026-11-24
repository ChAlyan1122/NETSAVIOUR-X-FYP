CREATE TABLE recovery_runs (
    id INTEGER PRIMARY KEY,
    observation_id INTEGER NOT NULL REFERENCES observations(id),
    incident_id INTEGER REFERENCES incidents(id),
    created_by INTEGER NOT NULL REFERENCES users(id),
    created_at TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('evaluated','approved','executed','failed','rolled_back')),
    selected_action TEXT,
    approved_by INTEGER REFERENCES users(id),
    approved_at TEXT,
    data TEXT NOT NULL CHECK(json_valid(data))
);
CREATE INDEX recovery_runs_case ON recovery_runs(incident_id,id DESC);
CREATE INDEX recovery_runs_observation ON recovery_runs(observation_id,id DESC);
CREATE TABLE recovery_audit (
    id INTEGER PRIMARY KEY,
    run_id INTEGER NOT NULL REFERENCES recovery_runs(id),
    user_id INTEGER NOT NULL REFERENCES users(id),
    at TEXT NOT NULL,
    stage TEXT NOT NULL,
    detail TEXT NOT NULL
);
CREATE INDEX recovery_audit_run ON recovery_audit(run_id,id);
