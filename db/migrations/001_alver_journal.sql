-- Al ver v1.9 PostgreSQL journal schema. Apply only after database backup.
CREATE TABLE IF NOT EXISTS alver_decisions (
  id TEXT PRIMARY KEY, market TEXT NOT NULL CHECK (market IN ('forex','crypto')),
  symbol TEXT NOT NULL, evaluated_at TIMESTAMPTZ NOT NULL, payload JSONB NOT NULL
);
CREATE INDEX IF NOT EXISTS alver_decisions_market_time ON alver_decisions(market,evaluated_at DESC);
CREATE TABLE IF NOT EXISTS alver_trade_outcomes (
  id TEXT PRIMARY KEY, strategy_id TEXT NOT NULL, market TEXT NOT NULL CHECK (market IN ('forex','crypto')),
  closed_at TIMESTAMPTZ NOT NULL, net_r DOUBLE PRECISION NOT NULL, payload JSONB NOT NULL
);
CREATE INDEX IF NOT EXISTS alver_outcomes_strategy_market_time ON alver_trade_outcomes(strategy_id,market,closed_at DESC);
CREATE TABLE IF NOT EXISTS alver_strategy_versions (
  strategy_id TEXT NOT NULL, version TEXT NOT NULL, market TEXT NOT NULL CHECK (market IN ('forex','crypto')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), approved_by TEXT, parameters JSONB NOT NULL,
  PRIMARY KEY(strategy_id,version,market)
);
