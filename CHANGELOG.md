## 1.19 — Kaggle worker and SILO v1.9 evaluation pipeline

- Added `services/kaggle_worker/worker.py` and `notebooks/kaggle_silo_worker.ipynb` for queue polling, completed Binance crypto candles (5m/1h/4h), Kronos three-candle inference, and worker completion.
- Added SILO API integration with `analyzeMarket` and `coordinateSiloV19`; completed jobs now persist core analysis and eight specialist-agent reports.
- Added Binance spot/perpetual endpoint selection; Forex is explicitly rejected pending broker feed and session-calendar support.
- Added integration contract test and Python syntax validation in GitHub Actions.
- Research sizing uses a normalized reference equity of 1, not the user's account balance; no trade execution is implemented.
- GitHub Actions validation passed: SILO Node/TypeScript integration tests and Python worker syntax check (run 52389992171).
- Railway/PostgreSQL and Kronos remain undeployed; no service, database, domain, secret or paid usage was created.

## 1.18 — SILO API and durable Kaggle queue

- Added Node.js 22 SILO API under `services/silo_api/` with PostgreSQL-backed durable job storage.
- Added authenticated TradingView alert intake, freshness/direction/price validation, idempotent enqueue and research-only tagging.
- Added lease-based worker claim for Kaggle/Colab, worker-owned completion, job status/result lookup and database health check.
- Added schema, Dockerfile, service documentation and GitHub Actions checks.
- Added architecture and deployment-gate documentation. Kaggle polling notebook, Kronos adapter and direct integration into `coordinateSiloV19` remain pending.
- No Railway deployment, database provisioning, domain, secret or paid resource was created. Deployment awaits explicit user approval.
