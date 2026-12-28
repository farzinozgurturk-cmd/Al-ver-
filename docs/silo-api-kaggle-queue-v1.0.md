# Al ver — three-runtime research architecture v1.3

## Active runtime roles
1. **GitHub** — source of truth, version history, CI and code review.
2. **Kaggle** — primary on-demand compute for local Kronos inference and SILO research.
3. **Google Colab** — secondary/fallback compute using the same scripts and notebooks.

Railway remains paused. Do not provision services, databases, domains or paid resources there.

## Local execution implemented
`services/local_runner/run_research.py` is the shared Python entry point used by both notebooks. It:
- downloads 400 completed candles per timeframe (5m, 1h, 4h) from Binance public spot or USD-M perpetual endpoints;
- excludes the currently forming candle;
- checks out Kronos source at immutable Git commit `67b630e67f6a18c9e9be918d9b4337c960db1e9a);
- resolves and records immutable Hugging Face commit SHAs for Kronos-small and Kronos-Tokenizer-base;
- performs three-candle local Kronos inference;
- calls `scripts/silo_local_runner.ts`, which imports the existing TypeScript engine and SILO v1.9 coordinator and runs all eight specialist agents;
- writes a timestamped JSON audit result and forecast CSV to the notebook's local output directory.

No PostgreSQL, hosted SILO API, hosted Kronos endpoint, queue worker, or Railway resource is required for this path. The previous queue/API source is retained but is not called by the local runner.

## Supported scope
Crypto spot and Binance USD-M perpetual only. Forex is blocked until a broker OHLCV feed and session-aware calendar exist. Binance public market data does not require a private API key.

## Operational boundary
Kaggle and Colab are manually started, temporary notebook sessions. They do not provide continuous 24/7 execution, a stable public API, or a continuously available TradingView webhook receiver. TradingView automated live intake remains inactive. The local runner does not pretend otherwise.

## Safety and audit
All outputs are research-only and explicitly mark `executionEnabled=false`. The engine uses normalized reference equity 1 solely for risk-gate geometry, not account sizing. No order placement code is invoked. Kronos model and tokenizer commit SHAs, source commit, data source, device and timestamp are written into output provenance.

## Validation
GitHub Actions runs the existing API tests, Python compilation, notebook JSON validation, and a synthetic local SILO smoke test that verifies eight specialist reports without requiring a database or hosted endpoint.
