# Al ver — Portfolio, Risk Control and Paper Trading

## Architecture choice

Keep the existing SILO v1.9 coordinator and eleven specialist agents as Al ver's decision layer. Use Hummingbot Condor as a reference for agent orchestration, per-agent P&L attribution, deterministic execution, auditability and multi-interface control; do not replace SILO or copy proprietary code.

Official references:
- Condor overview: https://hummingbot.org/condor/
- Condor documentation: https://condor.hummingbot.org/introduction
- Portfolio view: https://github.com/hummingbot/condor-docs/blob/main/getting-started/portfolio.mdx
- Agent architecture: https://github.com/hummingbot/condor/blob/main/condor/agents/README.md
- Strategy controllers: https://github.com/hummingbot/condor-docs/blob/main/bots/controllers.mdx

## Product modules

1. **Dashboard / Overview** — mode indicator (Research / Paper / Live-disabled), equity curve, daily P&L, drawdown, active agents, open positions, data health and latest alerts.
2. **Portfolio** — unified balances and holdings by venue/asset; open positions; exposure; realized/unrealized P&L; fees; allocation; strategy/agent attribution; historical snapshots. Real exchange reads remain opt-in and read-only.
3. **Risk Center** — per-trade risk, aggregate open risk, max notional, max open positions, daily loss, peak-to-trough drawdown, stale-data veto, invalid stop/target veto and emergency stop. Deterministic limits cannot be raised by an AI agent.
4. **Paper Trading** — virtual balance, simulated entries/exits, configurable fees/slippage, stop-loss and take-profit lifecycle, closed-trade journal and duplicate-candle protection. No exchange order API.
5. **Strategy Lab / Backtests** — versioned bot profiles, parameter validation, historical backtests, out-of-sample validation, walk-forward tests and fee/slippage sensitivity.
6. **Bots & Agents** — per-agent status, P&L attribution, health, last decision, evidence, confidence score (heuristic, not probability), start/pause controls and audit log.
7. **Settings / Security** — exchange API keys stored only as secrets, read-only permissions by default, no withdrawal permission, role-based access, configuration versioning and explicit mode separation.
8. **Data Health / Observability** — provider status, timestamps, freshness, retry counts, rate limits, latency, model availability and graceful degradation.

## Implemented in this change

- `src/trading/paper-portfolio.ts`: deterministic virtual portfolio and risk governor.
- `scripts/paper-trading.test.ts`: lifecycle, sizing, fees, TP, deduplication, emergency lock and resume checks.
- Virtual starting equity defaults to 10,000 USDT and is not an exchange balance.
- Risk sizing includes estimated stop-exit slippage and round-trip fees. Closed trades carry strategy/agent attribution and net P&L. Defaults: 0.5% risk per trade, 2% aggregate open risk, 2% daily loss, 5% max drawdown, five concurrent positions, 100% aggregate portfolio notional cap, 5 bps fees and 3 bps adverse slippage.
- If stop and target both appear inside one OHLC candle, simulation assumes the stop was hit first.
- Closed trade history is capped at the latest 1,000 records.
- Paper state is JSON and can be persisted by the research runner; Kaggle/Colab session storage is temporary and must not be mistaken for durable hosting. State writes use a temporary file followed by an atomic rename.
- `dashboard/index.html` is a local, read-only viewer for the exported `paper_portfolio.json`; it validates imported data and shows P&L, fees, risk, positions, closed trades and agent/strategy attribution. It does not send exchange requests.
- Kaggle and Colab notebooks bundle run outputs and paper state into `alver_results.zip` for download from the notebook output/files panel.

## Runtime decisions

- GitHub remains the source of truth.
- Kaggle remains primary temporary compute; Colab remains fallback.
- Railway remains disabled; no paid hosting or services are introduced.
- The notebook runner is batch research, not a 24/7 web server.
- A hosted multi-user dashboard, authenticated control API and persistent database are a separate deployment stage. Do not expose exchange credentials or a trading API publicly.
- Live trading remains disabled. No real orders, withdrawals or transfers are added here.

## Exchange execution readiness — not enabled

The Classic Futures connector is a separate adapter and is not called by the SILO research runner. Its current safeguards and remaining blockers are explicit:

- Read-only account-position checks use the General permission; credentials are read from runtime secrets and are never printed.
- Order input validation rejects malformed symbols, side/type, non-integer contract size, ambiguous `reduceOnly`, invalid client order IDs, non-finite limit prices, fractional leverage and overlong remarks.
- The exchange's `/api/v1/orders/test` endpoint is available for non-matching validation; it does not place an order into the matching engine. The live endpoint is separately gated by a per-call confirmation and `ALVER_KUCOIN_LIVE_TRADING=true`.
- Public contract metadata is now fetched before the exchange test-order or live-order endpoint and checked for open status, lot size, tick size, maximum quantity, maximum price and maximum leverage.
- **Not yet complete:** live adapter is not wired to SILO; paper risk sizing is not yet converted into exchange contract units using the contract multiplier; native stop/TP placement, order-state reconciliation, duplicate-submit recovery, and account/position-mode preflight are not complete.
- Therefore the live endpoint must remain unused and the live environment flag must remain unset. Passing unit tests is not authorization or proof of exchange-account readiness.

Official API references: [KuCoin Futures contract details](https://www.kucoin.com/docs-new/rest/futures-trading/market-data/get-symbol), [test order endpoint](https://www.kucoin.com/docs-new/rest/futures-trading/orders/add-order-test), and [live order endpoint](https://www.kucoin.com/docs-new/rest/futures-trading/orders/add-order).

## Verification boundary

Run `npx --yes tsx scripts/paper-trading.test.ts` for the new unit tests. The `.github/workflows/paper-portfolio.yml` workflow runs both the paper lifecycle tests and the SILO runner integration test on relevant pull requests and pushes. GitHub-side source edits do not prove that the user's Kaggle/Colab runtime or an exchange account has executed successfully.
