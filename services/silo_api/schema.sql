CREATE TABLE IF NOT EXISTS silo_jobs (
 id BIGSERIAL PRIMARY KEY, source TEXT NOT NULL, external_id TEXT NOT NULL,
 job_type TEXT NOT NULL DEFAULT 'tradingview_alert', payload JSONB NOT NULL,
 status TEXT NOT NULL DEFAULT 'queued' CHECK(status IN ('queued','processing','completed','failed')),
 attempts INTEGER NOT NULL DEFAULT 0, max_attempts INTEGER NOT NULL DEFAULT 5,
 worker_id TEXT, lease_until TIMESTAMPTZ, result JSONB, last_error TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 completed_at TIMESTAMPTZ, UNIQUE(source,external_id)
);
CREATE INDEX IF NOT EXISTS silo_jobs_claim_idx ON silo_jobs(status,lease_until,created_at);
