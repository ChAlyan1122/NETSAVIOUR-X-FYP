CREATE TABLE ghost_attempts (
  attempt_id TEXT PRIMARY KEY,
  service_id TEXT NOT NULL REFERENCES services(id),
  actor_id INTEGER NOT NULL REFERENCES users(id),
  first_seen_at TEXT NOT NULL,
  client_seen_at TEXT,
  client_at TEXT,
  server_at TEXT,
  CHECK (client_seen_at IS NOT NULL OR server_at IS NOT NULL)
);
CREATE INDEX ghost_recent ON ghost_attempts(first_seen_at);
CREATE INDEX ghost_service_recent ON ghost_attempts(service_id,first_seen_at);
CREATE TABLE same_net_certificates (
  certificate_id TEXT PRIMARY KEY,
  observation_id INTEGER NOT NULL REFERENCES observations(id),
  actor_id INTEGER NOT NULL REFERENCES users(id),
  created_at TEXT NOT NULL,
  transformation TEXT NOT NULL,
  outcome TEXT NOT NULL,
  data TEXT NOT NULL CHECK(json_valid(data))
);
CREATE INDEX same_net_history ON same_net_certificates(observation_id,created_at);
