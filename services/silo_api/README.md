# Al ver SILO API and durable research queue

Node.js 22 API intended for Railway. It receives validated TradingView observations, persists them to PostgreSQL, and exposes a pull-based worker contract for Kaggle/Colab. Worker results are evaluated by the existing TypeScript `analyzeMarket` and `coordinateSiloV19` modules. Research-only; it does not place trades.

## Routes
- GET /health — PostgreSQL readiness.
- POST /v1/alerts — receiver-to-SILO intake; Bearer SILO_INGEST_TOKEN. Validates and durably enqueues one alert. Unique (source, external_id) prevents duplicate enqueue.
- POST /v1/jobs/claim — worker claims one queued/expired job; Bearer SILO_WORKER_TOKEN. JSON: {"workerId":"kaggle-worker-01"}.
- POST /v1/jobs/:id/complete — worker submits workerId and result. API validates ownership, runs the SILO v1.9 coordinator on returned m5/h1/h4 candles, and stores the engine + eight-specialist evaluation.
- GET /v1/jobs/:id — authenticated result/status lookup using SILO_INGEST_TOKEN.

## Railway variables
DATABASE_URL from PostgreSQL; SILO_INGEST_TOKEN and SILO_WORKER_TOKEN are separate random secrets, each at least 32 characters. Port 8080. Build from repository root with Dockerfile path services/silo_api/Dockerfile. The image includes src/trading TypeScript modules and starts with tsx.

Set receiver ALVER_SILO_INGEST_URL to https://<silo-api-domain>/v1/alerts and ALVER_SILO_INGEST_TOKEN equal to SILO_INGEST_TOKEN. TradingView-facing authentication remains disabled as requested; internal receiver-to-SILO auth remains mandatory.

## Kaggle worker
Notebook: notebooks/kaggle_silo_worker.ipynb. Worker source: services/kaggle_worker/worker.py. Add Kaggle Secrets SILO_API_URL (base URL), SILO_WORKER_TOKEN, KRONOS_ENDPOINT (base URL), and KRONOS_API_KEY. Optional ALVER_MARKET_TYPE=spot or perpetual and SILO_WORKER_ID. Run the notebook only after Railway SILO API/PostgreSQL and the private Kronos inference endpoint are deployed. Worker fetches closed Binance crypto candles for 5m/1h/4h, requests a three-candle Kronos forecast on the alert timeframe, then posts all data to the API. Binance spot and USD-M perpetual candle endpoints are selected by market type. Forex is intentionally rejected until a broker data feed and session calendar are configured.

## Risk and sizing
The current API uses a normalized reference equity of 1 solely to let the deterministic risk gate validate geometry in research runs. The returned plan is NOT the user's account sizing, is not suitable for execution, and must be replaced with a configured account-specific risk context before any paper/live order workflow. The system has no order execution route.

## Limits
Kaggle is on-demand compute, not a guaranteed 24/7 worker. If it disconnects, jobs remain queued and expire/retry; Railway-hosted core API remains available. The worker currently uses public Binance market data only. Pin an immutable Hugging Face model revision and validate it before production. Add HTTPS/WAF, observability and operational retry/dead-letter review before public launch. No Railway resources, database, domain, secret or paid usage are created by this code change.
