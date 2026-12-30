# Al ver — Dashboard and Product Experience Specification

This is the UI blueprint for the Al ver control surface. It is not a claim that a hosted dashboard has already been deployed.

## Navigation

Desktop uses a compact left sidebar; mobile uses a five-item bottom navigation with secondary pages in a More sheet.

- Overview
- Portfolio
- Positions
- Bots & Agents
- Strategy Lab
- Backtests
- Paper Trading
- Risk Center
- Data Health
- Alerts & Audit
- Settings

A persistent header shows the selected market/symbol, timeframe, last data update, connection health and a highly visible operating mode: **RESEARCH**, **PAPER**, or **LIVE DISABLED**. Real and virtual balances are never combined.

## Main screens

### Overview
- Equity curve and daily/weekly/monthly P&L.
- Total virtual equity, realized/unrealized P&L, open risk, drawdown and fees.
- Open positions and latest closed trades.
- SILO consensus, specialist status and evidence freshness.
- Provider health and latest warnings.

### Portfolio
- Unified balance table grouped by exchange and asset.
- Asset allocation and venue allocation charts.
- Open positions with side, size, average entry, mark, stop, targets, liquidation distance when available, unrealized P&L and fees.
- Closed-trade journal with net P&L after fees.
- Strategy/agent attribution; sample size and win rate shown beside P&L to avoid misleading small-sample rankings.
- Paper and exchange portfolios shown in separate tabs and never blended.

### Risk Center
- Per-trade risk and aggregate open risk gauges.
- Daily loss and peak-to-trough drawdown against hard limits.
- Max notional and concurrent position limits.
- Stop-loss/target validation and stale-data status.
- Emergency stop control with confirmation and a visible locked state.
- Risk limits are deterministic, versioned and cannot be changed by an AI agent.

### Bots & Agents
- One row/card per agent: active/paused/error, market coverage, last tick, decision, evidence quality, latency, current exposure and attributed P&L.
- Per-agent logs and decision replay.
- Enable/disable and paper-only run controls.
- A model timeout or outage degrades to deterministic SILO logic; it must not freeze the dashboard or execution safeguards.

### Strategy Lab and Backtests
- Versioned strategy profiles with immutable run settings.
- Parameter validation and safe defaults.
- In-sample, out-of-sample and walk-forward reports.
- Fee, slippage and funding sensitivity.
- Results include sample size, maximum drawdown, exposure, profit factor and limitations; no strategy is ranked by raw return alone.

### Paper Trading
- Virtual starting balance and currency.
- Simulated orders, fills, fees, slippage and position lifecycle.
- Stop/target events, closed-trade journal, equity curve and exportable state.
- Clear label: **SIMULATED — NO REAL ORDERS**.

### Settings
- Market/data provider settings and rate-limit policy.
- Per-symbol and per-timeframe strategy profiles.
- Risk limits and paper account settings.
- Exchange connections stored as server-side secrets; read-only permission by default and no withdrawal permission.
- Configuration history, audit log and restore-to-previous-version.

## Access, login, identity and advertising

- Local-only single-user mode may bind to loopback and require no account sign-in.
- Any hosted/private deployment must use a supported authentication provider, secure sessions, optional/passkey or TOTP MFA, rate limiting and audit logs.
- Al ver should not collect identity documents or perform KYC merely to display research or paper-trading features. Exchange-side KYC remains with the exchange. If a future regulated service legally requires verification, that becomes a separate explicit product/legal decision.
- No advertising placements, sponsored strategy ranking or paid signal promotion in the trading workspace.
- No custody, withdrawals or transfer features.

## Interaction rules

- Every action clearly states whether it affects research, paper simulation or a real exchange account.
- The current release exposes research and paper simulation only. Live controls are absent/disabled.
- Destructive controls require a confirmation step and are recorded in the audit log.
- Empty, stale or unavailable data is labeled; no fabricated balance, signal or status.
- Responsive layout, keyboard access, readable contrast and fast initial render are release requirements.

## Competitive product review and design decisions

The following public product flows and official documentation were reviewed as reference patterns. Al ver uses the general interaction principles, not copied source code, proprietary layouts, branding or assets.

### Hummingbot Condor
- Entry flow: Telegram `/start` for service status, `/keys` for exchange credentials, then `/portfolio` to verify balances; `/web` opens a short-lived authenticated dashboard link.
- Main areas: Portfolio, Trading, Executors, Agents and Bots. Portfolio includes historical value, asset distribution, positions and exchange breakdown; agent P&L is tracked separately.
- Al ver decision: keep SILO agents and per-agent attribution visible, separate the portfolio from strategy/executor controls, and never expose long-lived login tokens in dashboard URLs.
- References: https://hummingbot.org/blog/introducing-condor-the-open-source-harness-for-trading-agents/ and https://condor.hummingbot.org/introduction

### 3Commas
- Terminal flow: choose exchange/API and direction, select a market, choose order type, then configure entry, multiple take-profit targets, stop-loss, breakeven and trailing-stop behavior. Demo mode is an explicit account mode; the documented demo account uses virtual funds and real market data.
- API security guidance: trading permission only, withdrawal permission disabled. Its current v2 transition documentation says the legacy v1 service was deactivated on 11 September 2026; Al ver should not depend on v1-specific UI or APIs.
- Al ver decision: use a staged trade-review screen with market, side, size, entry, stop, targets, estimated fees/slippage and risk budget all visible before any future live approval. Paper mode must be a separate environment, never a small label on a live order form.
- References: https://help.3commas.io/en/articles/16281054-trading-terminal-overview, https://help.3commas.io/en/articles/16281106-demo-trading-guide, https://help.3commas.io/en/articles/16281186-create-and-connect-api-keys, and https://help.3commas.io/en/articles/16245835-3commas-v2-everything-you-need-to-know

### Altrady
- Dashboard flow: a home overview with Positions, Markets, Bots and Balances; left navigation separates Trading, Charts, Bots, Portfolio and Market Explorer. Positions are divided into Pending, Open and Closed.
- Trade flow: Smart Positions group entry, take-profit and stop-loss into one plan. The journal tracks net results after fees; Risk Management checks each order against an assigned risk profile before it reaches an exchange. API guidance keeps withdrawals disabled.
- Al ver decision: preserve a clear Pending/Open/Closed lifecycle, show net P&L and fees separately, enforce deterministic risk checks before any order, and keep exchange balances separate from virtual equity.
- References: https://help.altrady.com/en/start-here/take-a-tour-of-the-dashboard, https://help.altrady.com/en/start-here/what-is-altrady, https://help.altrady.com/en/trading-journal/how-altrady-enforces-risk-rules, and https://www.altrady.com/features

### Resulting Al ver UX priorities
1. Research, Paper and Live-disabled modes are persistent, unmistakable and financially isolated.
2. The overview prioritizes equity, net performance, fees, open exposure, drawdown and data freshness.
3. Every future order review must show the exact exchange, account, symbol, side, size, order type, leverage, margin mode, stop, targets, fee estimate and worst-case risk before approval.
4. Risk checks are server-side/deterministic; agents can recommend but cannot raise risk limits or bypass vetoes.
5. The first deliverable remains a local read-only dashboard. A hosted dashboard and live order controls are separate releases and require explicit authorization.

## Implementation boundary

The current repository change adds the paper portfolio/risk engine and its runner integration. This document defines the next interface layer. A persistent hosted dashboard needs an approved always-on host and an authenticated API; Kaggle/Colab sessions are temporary compute and are not suitable as a 24/7 web server. Railway remains disabled and no paid hosting is introduced.
