ALTER TABLE services ADD COLUMN criticality TEXT NOT NULL DEFAULT 'medium'
    CHECK(criticality IN ('critical','high','medium','low'));
UPDATE services SET criticality=CASE priority WHEN 1 THEN 'critical' WHEN 2 THEN 'high' ELSE 'low' END;

CREATE TABLE lab_runs (
    id INTEGER PRIMARY KEY,
    profile TEXT NOT NULL CHECK(profile IN ('link_failure','server_down','healthy','congestion')),
    seed INTEGER NOT NULL,
    horizon_seconds INTEGER NOT NULL CHECK(horizon_seconds IN (30,60)),
    created_at TEXT NOT NULL,
    created_by INTEGER NOT NULL REFERENCES users(id),
    step INTEGER NOT NULL DEFAULT 0 CHECK(step>=0 AND step<=total_steps),
    total_steps INTEGER NOT NULL CHECK(total_steps>0),
    status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','complete'))
);
ALTER TABLE observations ADD COLUMN lab_run_id INTEGER REFERENCES lab_runs(id);
ALTER TABLE observations ADD COLUMN lab_step INTEGER;
CREATE UNIQUE INDEX observation_run_step ON observations(lab_run_id,lab_step) WHERE lab_run_id IS NOT NULL;
CREATE INDEX observation_stream ON observations(service_id,lab_run_id,id DESC);

ALTER TABLE incidents ADD COLUMN last_observation_id INTEGER REFERENCES observations(id);
ALTER TABLE incidents ADD COLUMN last_seen TEXT;
ALTER TABLE incidents ADD COLUMN observation_count INTEGER NOT NULL DEFAULT 1;
ALTER TABLE incidents ADD COLUMN pattern TEXT NOT NULL DEFAULT 'isolated';
ALTER TABLE incidents ADD COLUMN priority_score INTEGER;
ALTER TABLE incidents ADD COLUMN priority_level TEXT;
UPDATE incidents SET last_observation_id=observation_id,last_seen=timestamp;
CREATE TABLE incident_observations (
    observation_id INTEGER PRIMARY KEY REFERENCES observations(id),
    incident_id INTEGER NOT NULL REFERENCES incidents(id)
);
CREATE INDEX incident_evidence ON incident_observations(incident_id,observation_id);
INSERT INTO incident_observations(observation_id,incident_id) SELECT observation_id,id FROM incidents;
