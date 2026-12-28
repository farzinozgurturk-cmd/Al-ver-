# Changelog

## 1.0 — Initial repository baseline

- Recorded the Al ver project identity and its connection to the existing Floot project.
- Established the release sequence: 1.0, 1.1, 1.2, and subsequent updates.
- Application source files are not included yet; they remain in Floot pending export.

## 1.1 — Trading signal engine foundation

- Added a deterministic TypeScript engine for 5m/1h/4h multi-timeframe analysis.
- Added EMA, RSI, ATR, relative-volume checks, explainable scoring, ATR stops and 1R/2R/3R targets.
- Added conservative position-risk sizing (default 0.5%, hard cap 1%).
- Added implementation notes and explicit live-data/backtest integration requirements.
- Not yet connected to Floot's user interface or a live execution venue; no live orders are placed.

## 1.2 — ChainGPT secondary analyst adapter

- Added a server-side adapter for ChainGPT's documented AI Signal API.
- Added filters for chain, sentiment, tags and time range, plus pagination.
- Capped the default request at 10 records to limit credit usage.
- Added API-key safety rules and documented that credentials must remain server-side.
- ChainGPT outputs are research-only and must not trigger order execution.
- Live API connection, Floot backend integration, and comparative accuracy tests remain pending.

## 1.3 — Kronos secondary analyst foundation

- Added a server-side TypeScript adapter contract for a separately hosted Kronos inference service.
- Added strict OHLCV validation, venue/market identity checks, forecast integrity checks and server-secret handling.
- Documented official model deployment considerations and a leakage-resistant walk-forward backtest protocol.
- Kronos remains research-only; inference hosting, live calls, backtests, paper trading and Floot UI integration are pending.

## 1.4 — SILO central decision brain foundation

- Added a central coordinator with six specialist roles: trend, momentum, volume, volatility, external intelligence, and risk guardian.
- Added weighted consensus, freshness/market-identity checks for external opinions, base-engine agreement, risk veto, and auditable LONG/SHORT/NO_TRADE output.
- Added SILO architecture and safety documentation.
- No order execution is performed. Floot integration, live feeds, deployed Kronos inference, normalized ChainGPT mapping, unit tests, walk-forward backtests and paper trading remain pending.

## 1.5 — SILO dual-market and learning foundation

- Added a normalized, read-only market-data boundary for Forex (MT5 bridge) and Crypto (CCXT-compatible exchanges).
- Added crypto OHLCV plus optional order-book, funding-rate and open-interest collection.
- Added news and economic-calendar provider interfaces.
- Added a separate Forex/Crypto outcome journal and net-R performance summaries.
- Added a 100-closed-trade review gate; strategy weights and risk limits are not changed automatically.
- No exchange orders are placed. MT5 bridge deployment, CCXT runtime configuration, news/calendar provider, persistent journal storage, UI integration, tests, backtests and paper trading remain pending.
