# Al ver — Kronos inference service

A FastAPI inference service around the upstream Kronos model. Committing these files does not deploy the service; deploy the container to a private host, configure secrets there, then set the Al ver backend endpoint.

## API contract

- POST /v1/forecast with Authorization: Bearer <KRONOS_API_KEY>
- Exactly 400–512 completed historical OHLCV candles.
- Exactly three caller-supplied future candle-open timestamps.
- Returns three forecast OHLCV candles, model provenance, generation time and warnings.
- No exchange orders, account access or trading execution.

The caller supplies future timestamps because crypto is continuous but Forex has sessions, weekends, holidays and daylight-saving transitions. Generate timestamps from the relevant venue/session calendar.

## Run locally

1. Copy .env.example to .env and set KRONOS_API_KEY.
2. From repository root run:
   docker build -f services/kronos_api/Dockerfile -t alver-kronos .
   docker run --env-file services/kronos_api/.env -p 8000:8000 alver-kronos
3. Check GET /health. Model loading is lazy and occurs on first inference.
4. Configure server-side KRONOS_ENDPOINT and KRONOS_API_KEY secrets in Al ver.

First inference downloads the configured Hugging Face checkpoint. CPU works but may be slow; benchmark on the target host and use a GPU where appropriate.

## Implementation notes

- Upstream source is pinned to Git commit 67b630e67f6a18c9e9be918d9b4337c960db1e9a.
- Model weights are loaded from Hugging Face. Pin KRONOS_MODEL_REVISION to an immutable tested revision before production.
- sample_count=3 averages three generated paths; it is not a calibrated confidence interval.
- Only wick bounds are normalized when needed; open/close are not altered.
- Production requires HTTPS, network restrictions, monitoring, rate limits and secret management.
- No historical accuracy or profitability claim is made. Run walk-forward evaluation and paper trading first.
