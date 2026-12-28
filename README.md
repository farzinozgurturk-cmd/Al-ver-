# Al ver

Al ver is a separate project for market analysis and trading workflows.

## Current implementation

- A standalone TypeScript signal engine is committed at `src/trading/engine.ts`.
- It analyzes 5m, 1h and 4h candles, combines EMA/RSI/ATR/relative-volume rules, scores setups, and creates ATR-based risk plans.
- Design and integration requirements: `docs/signal-engine-v1.1.md`.
- The engine is deterministic and explainable. It does not place orders.

## Existing application

The working application remains in Floot:
- Floot project ID: `deab792b-23f1-4f8b-aefd-db627c8c5613`
- Its original application source has not yet been exported into this repository.
- The standalone engine in this repository has not yet been integrated into the Floot UI or connected to live market-data feeds.

## Versioning

- `1.0` — initial repository baseline
- `1.1` — standalone multi-timeframe signal engine foundation
- `1.2` — ChainGPT secondary analyst adapter foundation
- `1.3` — Kronos secondary analyst adapter contract and backtest protocol

Preserve earlier versions in Git history and keep the changelog aligned with implemented changes.

## Safety

Signals are research outputs, not guarantees. Backtest with realistic fees, spread, slippage and funding, then paper-trade before considering live execution. Never use raw positionUnits as a broker lot size until contract specifications are applied.

## Secondary analyst: Kronos (v1.3 foundation)

- Adapter: `src/trading/kronos.ts`
- Integration and validation plan: `docs/kronos-integration-v1.3.md`
- Kronos is a separate, research-only forecaster; it does not replace the deterministic engine or ChainGPT and cannot place orders.
- The adapter expects a separately hosted Python inference service. That service is not deployed; no live inference or accuracy result is claimed.


## SILO central decision brain (v1.4 foundation)

- Coordinator: `src/trading/silo.ts`; architecture: `docs/silo-architecture-v1.4.md`.
- Six specialist roles: trend, momentum, volume, volatility, external intelligence (Kronos/normalized analyst opinions), and risk guardian.
- SILO aggregates weighted independent assessments and returns LONG, SHORT, or NO_TRADE. The base engine must agree by default; risk vetoes block entry.
- This is a deterministic orchestration foundation, not a deployed multi-agent LLM service. It does not execute orders.
- Live feed, Floot UI/backend integration, schema-validated ChainGPT mapping, Kronos inference hosting, tests, walk-forward backtests and paper trading remain pending.
