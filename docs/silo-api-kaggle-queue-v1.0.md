# Al ver SILO API + Kaggle queue v1.1

## Data flow
1. TradingView alert reaches the existing receiver (public-edge authentication remains disabled per request; internal bearer authentication remains mandatory).
2. Receiver forwards the normalized alert to SILO API.
3. SILO validates and stores one unique job in PostgreSQL.
4. Kaggle notebook starts the worker; it claims jobs with a 90-second lease.
5. Worker fetches closed Binance crypto candles for 5m/1h/4h and calls Kronos for three future candles on the alert timeframe.
6. Worker posts candles and forecast to SILO API.
7. SILO API runs the existing `analyzeMarket` and `coordinateSiloV19` pipeline, including all eight specialist agents, then stores the evaluation.

## Runtime responsibilities
Railway is the intended always-on host for API and PostgreSQL. Kaggle is on-demand compute, not a guaranteed 24/7 host. Colab can run the same worker as fallback. GitHub stores source and audit history.

## Implementation boundary
The API/queue, worker script, Kaggle notebook, Kronos request adapter and SILO coordinator invocation are implemented in source. No hosted endpoints are active until Railway API/PostgreSQL and Kronos are deployed and configured. Forex processing is not enabled; it requires a broker feed and session calendar. Worker result currently uses normalized reference equity 1 for research-only risk geometry, not actual account sizing.

## Security / safety
TradingView-facing authentication remains disabled by user request. Receiver-to-SILO and worker-to-API bearer tokens remain mandatory and separate. Store secrets only in Railway variables and Kaggle Secrets. No broker order route exists.

No Railway service, PostgreSQL database, public domain or paid usage is created by these code changes. Deployment requires explicit user approval because Railway trial credits/billing may be consumed. An end-to-end smoke test is required before configuring the TradingView URL.
