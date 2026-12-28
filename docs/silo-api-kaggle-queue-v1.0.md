# Al ver SILO API + Kaggle queue v1.0

## Data flow
1. TradingView alert reaches the existing receiver.
2. Receiver validates it and forwards over its internal bearer-authenticated channel to POST /v1/alerts.
3. SILO API validates and persists a unique job in PostgreSQL.
4. Kaggle or Colab polls POST /v1/jobs/claim and receives a leased job.
5. Worker performs research computation and posts results to POST /v1/jobs/{id}/complete.
6. Result is stored against the durable job for later SILO consumption.

## Responsibility split
Railway hosts the always-on API and PostgreSQL queue. Kaggle is on-demand compute, not a 24/7 host. Colab can run the same worker contract as fallback. GitHub stores source and audit history.

## Implementation boundary
HTTP intake, PostgreSQL schema, deduplicated enqueue, lease-based claim, worker completion and health endpoint are implemented under services/silo_api. Kaggle polling loop, Kronos inference adapter and mapping forecast results into coordinateSiloV19 remain follow-up integration. This is not yet a live end-to-end feed.

## Security and deployment
TradingView-facing authentication remains disabled by user request. Receiver-to-SILO and worker-to-API bearer tokens remain mandatory and separate. Store secrets only in Railway variables and Kaggle secrets. No broker orders are supported.

No Railway service, PostgreSQL database, public domain or paid usage is created by this commit. Deployment requires explicit approval because trial credits/billing may be consumed. End-to-end test is required before configuring TradingView.
