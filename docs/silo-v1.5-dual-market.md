# SILO v1.5 — dual-market, self-improving architecture

## Scope
SILO is the shared decision and learning coordinator for two isolated market domains:
- **Forex:** MT5 read-only candle feed, instrument metadata, economic calendar and news.
- **Crypto:** CCXT-compatible exchange feeds for spot and perpetual markets; OHLCV, order book, funding and open interest when the venue supports them.

Each domain must retain separate data provenance, instruments, strategy parameters, risk limits, evaluation records and performance statistics. Never mix forex and crypto observations into one training/evaluation bucket.

## Added foundations
- `src/trading/market-data.ts`: normalized read-only market-data contracts; CCXT-compatible crypto adapter; authenticated MT5 read-only bridge client; news/economic-calendar provider interfaces.
- `src/trading/learning.ts`: outcome journal schema, net-R strategy metrics and minimum sample gate for review.
- Existing `engine.ts`, `kronos.ts`, `chaingpt.ts`, and `silo.ts` remain separate analysis components.

## Provider setup still required
1. Install and configure a supported CCXT exchange instance on the server. Select venue and market type explicitly; do not assume spot and perpetual symbols are interchangeable.
2. Deploy a small MT5 bridge near the terminal or trading host. It must expose only read-candles/quote/account-metadata endpoints, authenticate requests, and never expose terminal credentials to the browser.
3. Implement a licensed news/economic-calendar provider behind `NewsCalendarPort`. The interface is not itself a live provider.
4. Configure server-side secrets. Never place API keys or MT5 credentials in client code or Git.
5. Map symbol contract metadata (tick size/value, contract multiplier, lot step, minimum size, quote currency) before calculating broker/exchange order quantity.

## Self-improvement safeguards
- Record every decision, including NO_TRADE, with timestamp, venue, market, strategy version and data provenance.
- Attach realized outcome only after the trade is closed; include fees, spread, slippage and funding.
- Evaluate forex and crypto independently using walk-forward/out-of-sample data.
- The journal computes metrics; it does **not** automatically alter live weights or risk limits.
- A candidate strategy needs at least 100 closed observations by default, then out-of-sample review and paper trading before a human-approved promotion.
- Keep a versioned audit trail of every strategy change.

## Safety and current status
Read-only data adapters only. No order placement, account withdrawal, private-key handling or live execution is implemented. CCXT must be configured with read-only public access where possible. MT5 bridge is a separately deployed service and has not been deployed by this commit. News/calendar provider is an interface pending provider selection. Kronos inference hosting, ChainGPT normalization, persistent journal storage, UI integration, unit tests, backtesting and paper trading remain pending. Do not describe this release as a live, autonomous profitable system.
