CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    expires_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS sessions_expiry ON sessions(expires_at);
CREATE TABLE IF NOT EXISTS login_failures (occurred INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS failures_time ON login_failures(occurred);
CREATE TABLE IF NOT EXISTS devices (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    role TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS links (
    id TEXT PRIMARY KEY,
    source TEXT NOT NULL REFERENCES devices(id),
    target TEXT NOT NULL REFERENCES devices(id),
    is_backup INTEGER NOT NULL DEFAULT 0 CHECK(is_backup IN (0,1))
);
CREATE TABLE IF NOT EXISTS services (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    endpoint TEXT NOT NULL REFERENCES devices(id),
    priority INTEGER NOT NULL CHECK(priority BETWEEN 1 AND 3)
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    start_at TEXT NOT NULL,
    end_at TEXT NOT NULL CHECK(end_at > start_at),
    expected_devices INTEGER NOT NULL CHECK(expected_devices > 0),
    expected_behavior TEXT NOT NULL CHECK(expected_behavior IN ('normal','elevated')),
    critical_service TEXT NOT NULL REFERENCES services(id),
    priority INTEGER NOT NULL CHECK(priority BETWEEN 1 AND 3)
);
CREATE INDEX IF NOT EXISTS events_scope ON events(critical_service,start_at,end_at);
CREATE TABLE IF NOT EXISTS observations (
    id INTEGER PRIMARY KEY,
    timestamp TEXT NOT NULL,
    source TEXT NOT NULL CHECK(source='simulated'),
    scenario TEXT NOT NULL,
    service_id TEXT NOT NULL REFERENCES services(id),
    payload TEXT NOT NULL CHECK(json_valid(payload))
);
CREATE INDEX IF NOT EXISTS observations_time ON observations(timestamp DESC);
CREATE TABLE IF NOT EXISTS observation_events (
    observation_id INTEGER NOT NULL REFERENCES observations(id),
    event_id INTEGER NOT NULL REFERENCES events(id),
    PRIMARY KEY(observation_id,event_id)
);
CREATE TABLE IF NOT EXISTS incidents (
    id INTEGER PRIMARY KEY,
    timestamp TEXT NOT NULL,
    observation_id INTEGER NOT NULL UNIQUE REFERENCES observations(id),
    service_id TEXT NOT NULL REFERENCES services(id),
    classification TEXT NOT NULL,
    severity TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','investigating','resolved')),
    action TEXT NOT NULL DEFAULT '',
    result TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS incidents_service ON incidents(service_id,classification,id);
CREATE TABLE IF NOT EXISTS incident_actions (
    id INTEGER PRIMARY KEY,
    incident_id INTEGER NOT NULL REFERENCES incidents(id),
    user_id INTEGER NOT NULL REFERENCES users(id),
    timestamp TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('open','investigating','resolved')),
    action TEXT NOT NULL,
    result TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS incident_actions_case ON incident_actions(incident_id,id);
CREATE TABLE IF NOT EXISTS experiments (
    id INTEGER PRIMARY KEY,
    observation_id INTEGER NOT NULL REFERENCES observations(id),
    created_at TEXT NOT NULL,
    action TEXT NOT NULL CHECK(action='backup_path'),
    payload TEXT NOT NULL CHECK(json_valid(payload)),
    status TEXT NOT NULL DEFAULT 'preview' CHECK(status IN ('preview','approved')),
    approved_by INTEGER REFERENCES users(id),
    approved_at TEXT
);

INSERT OR IGNORE INTO devices VALUES
 ('student','Student lab','student'),('teacher','Faculty workstation','teacher'),
 ('admin','IT workstation','administrator'),('access','Access switch','switch'),
 ('core','Core switch','switch'),('server','Campus application server','server'),
 ('internet','Internet gateway','gateway');
INSERT OR IGNORE INTO links VALUES
 ('lab','student','access',0),('faculty','teacher','access',0),
 ('office','admin','access',0),('uplink','access','core',0),
 ('primary','core','server',0),('wan','core','internet',0),
 ('backup','access','server',1);
INSERT OR IGNORE INTO services VALUES
 ('exam','Examination Portal','server',1),('records','Student Records','server',2),
 ('internet','General Internet','internet',3);
