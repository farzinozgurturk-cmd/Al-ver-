## Three-part operating architecture — GitHub + Kaggle + Google Colab

- **GitHub:** source of truth, version control, CI checks, change history and research artifacts.
- **Kaggle:** primary on-demand compute for crypto market research and Kronos experiments.
- **Google Colab:** secondary/fallback compute using the same research code and input/output contract.

**Railway is paused and is not part of the active architecture.** No Railway service, database, domain, deployment, paid plan or credit usage is authorized. Codespaces is not part of this three-part runtime.

## Current SILO pipeline status

The SILO coordinator and specialist agents are in the repository. The active local runner executes candles, optional Kronos, SILO and a deterministic paper portfolio directly in Kaggle/Colab without PostgreSQL, a hosted SILO API or a hosted Kronos endpoint. It also collects read-only Bitcoin network context (mempool pressure, fee estimates and recent block activity) through mempool.space and passes it to a ninth specialist, **On-Chain Intelligence**. This agent provides contextual network-activity evidence and explicitly abstains from LONG/SHORT: mempool congestion is not a standalone price-direction signal. It does not claim exchange-flow attribution.

The older TradingView → receiver → PostgreSQL queue → worker pipeline remains inactive. Kaggle and Colab are on-demand sessions, not always-on public webhook/API hosts. TradingView live intake and 24/7 processing remain disabled until a separately approved always-on host is selected.

Forex remains disabled until a broker feed and session calendar are integrated. Current analysis is research-only: no broker orders, no actual account sizing, and normalized reference equity 1 is only for risk-gate geometry.

## TradingView Bitcoin trend-momentum strategy

A Pine Script strategy titled **استراتژی روند-مومنتوم بیت‌کوین** is available at `tradingview/bitcoin_trend_momentum_strategy.pine`. It combines EMA trend structure, RSI/MACD momentum confirmation and ATR-based simulated exits. It is for TradingView backtesting/research only; it does not place live broker orders. See [the usage and safety notes](docs/tradingview-bitcoin-trend-momentum.md).


## Runtime resilience update
Kronos is an optional advisory component. If its source download, model loading, dependency import, or inference fails, the local runner continues with Binance completed OHLCV, the base engine, and the specialist agents; the saved JSON explicitly records whether Kronos was available, disabled, or unavailable. Set `ALVER_ENABLE_KRONOS=false` to skip Kronos. The Kaggle and Colab notebooks now default the forecast timeframe to `1h`, fetch and fast-forward to the latest `origin/main`, and do not install/clone Kronos in a mandatory setup cell. A missing Kronos forecast is not silently represented as a successful forecast.

## Additional implemented research inputs

- **Binance CVD:** the local runner collects a rolling snapshot of up to 1,000 aggregate trades and passes aggressive-buy/sell pressure to the tenth specialist. It is a limited snapshot, not exchange-wide cumulative volume.
- **Bitcoin on-chain context:** mempool.space is the public fallback; an existing Bitcoin Core node can be used through read-only RPC secrets. Network congestion never independently creates a LONG/SHORT vote.
- **Toobit USDT-M Futures connector:** Toobit is the sole active exchange target. Signed read-only balance, positions, and leverage/mode queries are implemented in `services/local_runner/toobit_futures.py`. Store credentials only in Kaggle/Colab Secrets. Live order placement is hard-disabled in this release. KuCoin network access is hard-disabled.
- **Three-candle forecast:** the v1.10 timeframe module and tests are present in `src/trading/forecast-timeframes.ts`; the forecast remains advisory, not a probability or guaranteed price path.

## Verification boundary

GitHub Actions has passed the paper portfolio lifecycle, SILO runner integration, dashboard smoke test, v1.9 TypeScript/component tests, SILO API/local-runtime tests, KuCoin connector unit tests, and Kaggle/Colab notebook validation. These are repository CI checks only. A real Kaggle or Colab notebook session, exchange secrets, Binance data retrieval and Kronos inference have not been executed in the user's runtime; do not treat them as verified until a real output archive is produced.


## Portfolio, Risk Control and Paper Trading

The local runner now simulates SILO decisions in a virtual portfolio by default. It records equity, realized/unrealized P&L, fees, open risk, positions and closed trades in `ALVER_OUTPUT_DIR/paper_portfolio.json` (default virtual equity: 10,000 USDT; not a real exchange balance). Default risk limits: 0.5% per trade, 2% aggregate open risk, 2% daily loss, 5% drawdown, five open positions, plus conservative fee/slippage assumptions. Set `ALVER_PAPER_TRADING=false` to disable the simulation. The simulator cannot send real orders. Kaggle/Colab session storage is temporary; download the output artifact to preserve state between sessions.

The read-only local dashboard is available at `dashboard/index.html` (open it in a browser and import `paper_portfolio.json` downloaded from Kaggle/Colab). It shows virtual equity, P&L, fees, risk, open positions, closed trades and agent/strategy attribution. See `dashboard/README.md`. A hosted multi-user dashboard, authenticated control API and persistent database are not deployed. Live execution remains disabled; no real exchange order can be sent by the research runner.


## Independent Cloud Studio workspace

Floot's useful workspace interaction model is being replaced with an original Al ver-owned workspace in `cloud-studio/public/index.html`. It includes project overview, preview, repository file navigation, SILO agents, research, paper portfolio, Kaggle/Colab runtimes, cloud reports, deployments, CI logs and settings. See [the workspace specification](docs/cloud-studio-workspace-spec.md).

The workspace integrates existing repository modules by linking to their real source paths; it does not claim that a notebook, agent or cloud service is running merely because its code exists. The hosted app is not yet deployed: Cloudflare account authorization, a D1 database ID, exact allowed origin and a server-side ingestion secret are still required. Railway remains disabled and no paid service is authorized.
