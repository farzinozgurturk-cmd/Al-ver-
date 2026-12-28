# Al ver v1.9 — infrastructure and paper-trading additions

- `paper-trading.ts`: in-memory simulated fills/positions with fee and slippage assumptions; no live broker API.
- `strategy-review.ts`: ranks candidates only after 100+ closed trades, positive expectancy, drawdown limit and out-of-sample or paper validation. Never auto-promotes.
- `api-gateway.ts`: server-side bearer authentication, per-client rate limiting and idempotency. Its state is in-memory; production must use Redis or another shared store.
- `observability.ts`: health and cycle metrics primitives; production exporter/alerts still need deployment.
- `storage-ports.ts`: PostgreSQL repository and Redis cache interfaces.
- `db/migrations/001_alver_journal.sql`: additive journal schema for decisions, outcomes and versioned strategies. Back up the database before applying.
- GitHub remains the source-control backup; a separate scheduled offsite backup is still a deployment task.

These are code foundations, not connected services. PostgreSQL/Redis instances, provider credentials, MT5 bridge, news/calendar provider, monitoring exporter and Floot UI have not been deployed or connected by this branch.
