# Changelog

## 1.0 — Initial repository baseline
- Recorded the Al ver project identity and its connection to the existing Floot project.
- Established the release sequence.
- Application source files are not included yet; they remain in Floot pending export.

## 1.1 — Trading signal engine foundation
- Added a deterministic multi-timeframe signal engine with EMA, RSI, ATR, explainable scoring, ATR stops and targets.
- Added conservative risk-sizing foundation and implementation notes.
- Live-data integration and order execution remain out of scope.

## 1.2 — ChainGPT secondary analyst adapter
- Added a server-side adapter for ChainGPT's documented AI Signal API.
- Added filters, pagination, API-key safety rules and research-only status.
- Live API connection and comparative accuracy tests remain pending.

## 1.3 — Kronos secondary analyst foundation
- Added a server-side TypeScript adapter contract and walk-forward backtest guidance.

## 1.4 — SILO central decision brain foundation
- Added six specialist roles, weighted consensus, external-opinion freshness checks, engine agreement and risk veto.
- Added auditable LONG/SHORT/NO_TRADE output.

## 1.5 — SILO dual-market and learning foundation
- Added normalized read-only Forex (MT5 bridge) and Crypto (CCXT-compatible) data boundaries.
- Added optional crypto order-book, funding-rate and open-interest collection.
- Added news/calendar interfaces and separate Forex/Crypto outcome metrics.

## 1.6 — TradingView alert intake and MT5 workflow
- Added TradingView webhook alert normalization as research-only input.
- Documented MT5 read-only bridge and broker eligibility checks for Iran.

## 1.7 — Three-candle Kronos forecast foundation
- Added a FastAPI service around the upstream Kronos-small model, with a pinned upstream source commit.
- Added authenticated inference for exactly three future OHLCV candles using 400–512 completed historical candles.
- Added session-aware future timestamp input so Forex closures are not fabricated.
- Added separate Crypto interval scheduling and a Forex broker-session calendar interface.
- Extended SILO's market identity checks to distinguish Forex CFDs from Crypto spot/perpetual data.
- Added a chart data contract separating observed candles from forecast candles.
- Added chronological walk-forward OHLC forecast evaluation.
- Added Python syntax and TypeScript source-check workflows plus local-secret ignore rules.
- Service deployment, live market-data wiring, Floot chart integration, actual backtest runs and paper trading remain pending.

## 1.8 — ChainGPT to SILO integration
- Added strict normalization of fresh ChainGPT AI Signal API records into SILO instrument-sentiment opinions.
- Added a server-side orchestration path that fetches ChainGPT signals, normalizes exact-symbol fresh opinions, and calls the central SILO coordinator; API failures fail closed and remain auditable.
- Restricted ChainGPT opinions to exact crypto base-symbol matches; Forex is excluded because this API is crypto signal intelligence.
- Added stale/future timestamp rejection, conflict abstention, conservative heuristic confidence and provenance tagging.
- Updated SILO to accept ChainGPT as instrument-level sentiment without falsely claiming venue or timeframe alignment; Kronos remains the candle-forecast specialist.
- Added automated normalizer tests and CI type-check coverage. API key, live endpoint access and live/paper validation remain deployment requirements.

## 1.9 — specialist agents and trading-system foundations (draft)
- Added eight independently callable SILO specialist agents: trend, momentum, volume, volatility, FVG, Gold, News and Risk. Risk can veto; specialist research cannot force trades.
- Added contract-aware position sizing with a 1% hard cap, trade lifecycle manager, chronological OHLC backtest harness and in-memory paper broker.
- Added non-overlapping research scheduler, strategy candidate review gate, API guard, observability primitives, PostgreSQL/Redis ports and additive journal migration.
- Added an integrated v1.9 SILO coordinator that runs the base consensus and eight specialist agents together; specialist Risk can veto but research agents cannot force a trade.
- Added dashboard view models and component tests.
- Merged into main after successful TypeScript checks and component tests (GitHub Actions run 52355507244). Deployment, provider connections, persistent storage and Floot UI integration remain pending.

## 1.11 — Kaggle + GratisVPS dual-runtime architecture
- Added an asynchronous outbound-pull worker contract: GratisVPS remains the lightweight always-on control plane and Kaggle performs ephemeral batch compute only.
- Defined job leasing, idempotent result submission, provenance/freshness checks, retries, audit, and fallback when Kaggle is unavailable.
- Documented fail-closed trading safety, provider limitations, deployment sequence and acceptance checks.
- Architecture documentation only: queue endpoints, worker notebook, provider deployment, replication and live integrations remain pending.

## 1.12 — Kaggle Kronos research notebook and runtime update
- Added a Kaggle notebook for public BTC/USDT OHLCV retrieval, validation, Kronos three-candle inference and a small chronological walk-forward forecast-error check.
- Added runtime documentation for Kaggle, Colab and Codespaces; GratisVPS is retired from the current architecture.
- Notebook scaffold and documentation only: Kaggle execution, GPU availability, model download and inference results remain unverified until the notebook is run in the user's Kaggle account.

## 1.13 — Unified Kaggle + Google Colab research workflow
- Defined Kaggle and Google Colab as complementary temporary workers using GitHub as the single source of truth.
- Added shared run metadata, runtime-specific report locations and rules for fair cross-runtime comparison.
- Documented Colab's use of the existing Kaggle notebook as a starting point, with portability validation still required.
- No Kaggle or Colab session was launched; actual runtime compatibility, GPU availability and inference remain unverified.

## 1.14 — Three-environment workflow: Kaggle, Colab and Codespaces
- Clarified GitHub Codespaces as the interactive development, debugging and test environment.
- Separated Codespaces work from GPU-oriented Kronos batch inference in Kaggle and Colab.
- Added task ownership, Git-based handoff, idle-resource and secret-handling rules.
- No Codespace was created or billed; no paid usage was enabled. Runtime executions remain unverified.

## 1.15 — TradingView webhook receiver scaffold
- Added a Node.js 22 HTTPS-ready webhook receiver with token authentication, payload-size limit, freshness validation, per-IP rate limiting and duplicate-alert protection.
- Added a strict downstream forwarding contract: TradingView alerts are acknowledged only after the configured SILO ingestion endpoint accepts them.
- Added service deployment instructions and automated Node.js tests in GitHub Actions.
- The receiver is source-only and not deployed. A SILO HTTP ingestion route, its server-side credentials, a public HTTPS host and a TradingView alert configuration are still required. No order execution is enabled.


## 1.16 — TradingView authentication temporarily disabled
- Disabled TradingView-facing token authentication by default, as requested; it can be re-enabled explicitly with `TRADINGVIEW_AUTH_ENABLED=true`.
- Kept payload validation, timestamp freshness, request-size limits, per-IP rate limiting, duplicate protection and the separate receiver-to-SILO bearer credential.
- Updated the alert JSON example and tests for both default-off and opt-in authentication modes.
- Public deployment remains blocked pending protected HTTPS hosting and a real SILO ingestion endpoint; no live TradingView connection or order execution is enabled.
