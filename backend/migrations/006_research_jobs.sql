CREATE TABLE research_jobs (
    id INTEGER PRIMARY KEY,
    actor_id INTEGER NOT NULL REFERENCES users(id),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    reduced INTEGER NOT NULL,
    status TEXT NOT NULL,
    phase TEXT NOT NULL,
    result TEXT CHECK(result IS NULL OR json_valid(result))
);
CREATE UNIQUE INDEX one_research_job ON research_jobs((1)) WHERE status IN ('running','cancel_requested');
