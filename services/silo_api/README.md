# Al ver SILO API and durable research queue

Node.js 22 API intended for Railway. It receives validated TradingView observations, persists them to PostgreSQL, and exposes a pull-based worker contract for Kaggle/Colab. Research-only; it does not place trades.

## Routes
- GET /health — PostgreSQL readiness.
- POST /v1/alerts — receiver-to-SILO intake; Bearer SILO_INGEST_TOKEN. Validates and durably enqueues one alert. Unique (source, external_id) prevents duplicate enqueue.
- POST /v1/jobs/claim — worker claims one queued/expired job; Bearer SILO_WORKER_TOKEN. JSON: {"workerId":"kaggle-worker-01"}.
- POST /v1/jobs/:id/complete — worker submits {"workerId":"...","result":{...}}; ownership is checked.
- GET /v1/jobs/:id — authenticated result/status lookup using SILO_INGEST_TOKEN.

## Railway variables
DATABASE_URL from PostgreSQL; SILO_INGEST_TOKEN and SILO_WORKER_TOKEN are separate random secrets, each at least 32 characters. Port 8080. Root directory: /services/silo_api. The service creates its table/index on startup.

Set receiver ALVER_SILO_INGEST_URL to https://<silo-api-domain>/v1/alerts and ALVER_SILO_INGEST_TOKEN equal to SILO_INGEST_TOKEN. TradingView-facing authentication remains disabled as requested; internal receiver-to-SILO auth remains mandatory.

## Worker contract
Kaggle/Colab polls /v1/jobs/claim, processes the returned payload, then posts its analysis/forecast to /v1/jobs/{id}/complete. Claims use a 90-second lease; expired jobs can be reclaimed. Include model revision and data provenance in results.

## Limits
The durable queue and API are implemented, but Kaggle's polling notebook, Kronos inference adapter and mapping results into coordinateSiloV19 remain a separate integration step. Add HTTPS/WAF, observability, retry/dead-letter handling and an end-to-end smoke test before production. No Railway resources/deployment or paid usage are created by this code change.
