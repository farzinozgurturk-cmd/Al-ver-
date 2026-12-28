# Legacy Al ver SILO API and durable research queue

This Node.js 22 service is retained for compatibility and future hosted deployments. It uses PostgreSQL and authenticated worker routes. It is **not part of the active three-runtime execution path** and is not deployed.

## Active execution path
Use `services/local_runner/run_research.py` from the Kaggle or Colab notebook. It fetches closed Binance crypto candles, runs Kronos inference locally, invokes the existing TypeScript SILO v1.9 coordinator and eight specialist agents, and writes JSON/CSV artifacts. It does not call this API or require PostgreSQL.

See `services/local_runner/README.md` and `docs/silo-api-kaggle-queue-v1.0.md`.

## Legacy routes
- GET /health
- POST /v1/alerts
- POST /v1/jobs/claim
- POST /v1/jobs/:id/complete
- GET /v1/jobs/:id

## Deployment status
Railway is paused by user instruction. No API host, database or public endpoint is deployed. Do not provision paid hosting or databases without explicit authorization.

## Safety
Research-only; no order execution. Forex is blocked until a broker feed and session calendar are integrated. Never store secrets in GitHub.
