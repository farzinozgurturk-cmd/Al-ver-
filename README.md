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
- `1.2` — next integration milestone: live data adapters, instrument metadata, tests/backtesting and Floot UI integration

Preserve earlier versions in Git history and keep the changelog aligned with implemented changes.

## Safety

Signals are research outputs, not guarantees. Backtest with realistic fees, spread, slippage and funding, then paper-trade before considering live execution. Never use raw positionUnits as a broker lot size until contract specifications are applied.
