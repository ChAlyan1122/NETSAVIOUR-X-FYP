CREATE TABLE assurance_decisions (
    run_id INTEGER PRIMARY KEY REFERENCES recovery_runs(id),
    observation_id INTEGER NOT NULL REFERENCES observations(id),
    fingerprint TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    stage TEXT NOT NULL,
    reason TEXT NOT NULL,
    report TEXT NOT NULL CHECK(json_valid(report))
);
CREATE INDEX assurance_input ON assurance_decisions(observation_id,run_id DESC);
CREATE TABLE flow_evidence (
    id INTEGER PRIMARY KEY,
    service_id TEXT NOT NULL REFERENCES services(id),
    observed_at TEXT NOT NULL,
    submitted_at TEXT NOT NULL,
    source TEXT NOT NULL CHECK(source IN ('authorized_flow_summary','encrypted_flow_summary')),
    features TEXT NOT NULL CHECK(json_valid(features)),
    prediction TEXT NOT NULL CHECK(json_valid(prediction)),
    anomaly TEXT NOT NULL CHECK(json_valid(anomaly)),
    actual_label TEXT CHECK(actual_label IN ('ordinary','suspicious')),
    labeled_by INTEGER REFERENCES users(id),
    labeled_at TEXT,
    UNIQUE(service_id,source,observed_at)
);
CREATE INDEX flow_evidence_recent ON flow_evidence(observed_at DESC);
