# SILO — Central Decision Brain (Al ver v1.4)

## Purpose
SILO is the central coordinator above Al ver's deterministic signal engine and independent research analysts. It checks agreement, data identity and freshness, applies risk vetoes, and returns **LONG**, **SHORT**, or **NO_TRADE** with an audit record.

## Seven specialist roles
1. **Trend** — checks 1h/4h EMA alignment.
2. **Momentum** — checks 5m RSI.
3. **Volume** — compares current 5m volume with the previous 20-candle average and checks candle direction.
4. **Volatility** — checks ATR relative to price and 5m EMA direction.
5. **External intelligence** — evaluates a validated Kronos forecast and/or normalized external opinions such as ChainGPT. Inputs must match symbol, venue, market type and interval and be fresh.
6. **Risk guardian** — vetoes missing or malformed entry/stop/target plans and checks directional geometry.\n7. **Bitcoin On-Chain Intelligence** — reports mempool transaction count/virtual size, fee estimates and recent block activity from a read-only public source. It abstains from LONG/SHORT because network congestion alone does not establish price direction; it does not identify exchange inflows/outflows.

The SILO coordinator is the central coordinating function: it aggregates weighted votes, detects disagreement, checks base-engine agreement, and emits the final decision.

## Decision policy
- Default minimum: 3 directional specialist votes and consensus score 70/100.
- The base Al ver engine must agree by default.
- Risk guardian veto always blocks entry.
- Missing, stale, mismatched, or conflicting external analysis cannot force a trade.
- Missing Kronos/ChainGPT output is an abstention, never a fabricated opinion.
- Any unmet condition returns NO_TRADE.
- Confidence is a heuristic score, not a calibrated probability.

## Safety and integration boundaries
- No exchange order, wallet operation, or trade execution is performed.
- TradePlan.positionUnits is not a broker lot size. Contract multiplier, tick value, lot step, minimum quantity, fees, spread, slippage and funding must be applied by a separate instrument-aware risk layer.
- The current risk guardian validates plan geometry. Account-equity percentage and liquidation-distance enforcement require account and instrument metadata in a future risk service; they are not claimed as complete.
- ChainGPT raw responses must not be passed directly as normalized opinions. A schema-aware server adapter must validate and map its response first.
- Kronos must be deployed and its output must pass the existing adapter checks before being supplied.
- All API keys remain server-side.

## Files
- Coordinator: src/trading/silo.ts
- Base engine: src/trading/engine.ts
- Kronos adapter contract: src/trading/kronos.ts
- ChainGPT adapter: src/trading/chaingpt.ts

## Verification still required
This commit adds the coordinator foundation only. It is not integrated into Floot, connected to live feeds, historically walk-forward backtested, or paper-traded. Add unit tests for each specialist, stale/mismatched forecasts, conflict handling, risk veto, and every NO_TRADE path before allowing SILO scores to influence live decisions.
