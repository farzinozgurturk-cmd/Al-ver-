# Al ver SILO API and durable research queue

Node.js 22 API source for validated alert intake, PostgreSQL-backed job storage and Kaggle/Colab worker coordination. Worker results are evaluated by the existing TypeScript `analyzeMarket` and `coordinateSiloV19` modules. Research-only; it does not place trades.

## Routes
- GET /health — PostgreSQL readiness.
- POST /v1/alerts — authenticated alert intake; durably enqueues one unique job.
- POST /v1/jobs/claim — authenticated worker claim.
- POST /v1/jobs/:id/complete — validates worker ownership, evaluates m5/h1/h4 candles with SILO v1.9 and stores the engine + eight-specialist result.
- GET /v1/jobs/:id — authenticated result/status lookup.

## Current deployment status — paused
Railway is excluded from the active architecture by user instruction. No API host, PostgreSQL database or public endpoint is deployed. Consequently these routes are source-code only and are not reachable.

The existing Kaggle worker at `services/kaggle_worker/worker.py` requires `SILO_API_URL`, `SILO_WORKER_TOKEN`, `KRONOS_ENDPOINT` and `KRONOS_API_KEY`. Do not start it until the API and Kronos endpoints are actually available. Colab can run the same worker contract only when those endpoints are available.

## Required next change
To run solely on GitHub + Kaggle + Colab, replace the hosted queue dependency with a self-contained notebook workflow: accept a research alert/input, fetch closed candles, run Kronos inference in the notebook/runtime, invoke the SILO coordinator locally, and write timestamped results to a GitHub artifact/commit. Kaggle and Colab must share the same implementation and pinned model revision.

## Risk and sizing
The current API uses normalized reference equity 1 solely for deterministic risk-gate geometry. It is not the user's account sizing and is not suitable for execution. There is no order execution route.

## Safety
Never store secrets in GitHub. Use Kaggle Secrets or Colab Secrets. TradingView-facing authentication remains disabled as requested; internal bearer auth must remain enabled if the hosted API path is restored. Forex is rejected until a broker feed and session calendar are integrated.
