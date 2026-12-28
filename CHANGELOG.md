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
- Added a server-side TypeScript adapter contract for a separately hosted Kronos inference service.
- Added OHLCV and forecast validation plus walk-forward backtest guidance.
- Inference hosting, live calls, backtests and paper trading remain pending.

## 1.4 — SILO central decision brain foundation
- Added six specialist roles, weighted consensus, external-opinion freshness checks, engine agreement and risk veto.
- Added auditable LONG/SHORT/NO_TRADE output.
- Unit tests, live feeds, walk-forward backtests and paper trading remain pending.

## 1.5 — SILO dual-market and learning foundation
- Added normalized read-only Forex (MT5 bridge) and Crypto (CCXT-compatible) data boundaries.
- Added optional crypto order-book, funding-rate and open-interest collection.
- Added news/calendar interfaces and separate Forex/Crypto outcome metrics.
- Added a 100-closed-trade review gate; no automatic strategy or risk changes.

## 1.6 — TradingView alert intake and MT5 workflow
- Added strict server-side normalization for TradingView webhook alerts, including token, identity, timestamp and price validation.
- TradingView alerts remain research-only; no order execution method was added.
- Documented MT5's separate Windows read-only bridge, TradingView webhook deployment, security requirements and broker eligibility checks for Iran.
- Actual MT5 terminal, webhook endpoint, persistent deduplication, Floot integration, tests and paper trading remain deployment tasks.
