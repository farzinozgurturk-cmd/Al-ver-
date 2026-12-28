# Al ver v1.9 — specialist agents and execution foundations

## Added in this branch
- `specialist-agents.ts`: independently callable trend, momentum, volume, volatility, FVG, Gold, News, Risk and Bitcoin On-Chain Intelligence agents. The on-chain agent reads mempool pressure, recommended fees and recent block activity; it abstains from directional price calls and does not infer exchange flows. Each emits an auditable report. The Risk agent can veto; research agents cannot force a LONG/SHORT decision.
- `risk-manager.ts`: broker-contract-aware lot sizing using tick size, tick value, lot step, minimum/maximum lot and estimated costs. Hard cap is 1% of equity.
- `trade-manager.ts`: deterministic trade lifecycle, partial target realization, stop handling and closure. Persistence and broker adapters are separate.
- `backtest.ts`: chronological single-position OHLC simulation, fees/slippage inputs, conservative stop-first handling when both stop and target are touched in one candle.
- `automation.ts`: non-overlapping 24/7 research-cycle scheduler with abort/stop control. It does not place orders.
- `dashboard.ts`: UI-neutral view model for markets, SILO decision, specialist reports, metrics and forecast candles.
- `v1.9.test.ts`: component tests for risk sizing, trade lifecycle, conservative backtest and specialist veto.
- `.github/workflows/alver-v19-checks.yml`: TypeScript checks and automated tests.

## Boundaries that remain
This is a source-code implementation branch, not a deployed system. The scheduler needs a persistent server process; the dashboard contracts need to be rendered in Floot; the journal needs a database adapter; backtests need real historical datasets and validated strategy rules; and live market feeds, MT5 bridge, news/calendar provider and Kronos hosting must be deployed. No live broker order execution is included. Paper trading should be validated before any live execution adapter is considered.

News agent input must come from a trusted provider with source, timestamp, relevance and sentiment evidence. It does not invent or independently verify sentiment.
