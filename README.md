## Active compute architecture — GitHub + Al ver HyperCompute

- **GitHub:** source of truth, version control, CI checks and change history.
- **Al ver HyperCompute:** the only active compute engine, running locally through HyperCore and using the host's available CPU/GPU.
- **Kaggle:** temporarily disabled; no notebook, worker, or runtime should be used.
- **Google Colab:** inactive fallback, not part of normal execution.

**Railway remains paused.** No paid GPU, cloud service, or automatic provisioning is enabled. The remote-GPU worker is implemented but remains opt-in and requires a separately provisioned GPU host.

## Current SILO pipeline status

The SILO coordinator and specialist agents are in the repository. The active local runner executes candles, optional Kronos, SILO and a deterministic paper portfolio through Al ver HyperCompute without PostgreSQL, a hosted SILO API or a hosted Kronos endpoint. It also collects read-only Bitcoin network context (mempool pressure, fee estimates and recent block activity) through mempool.space and passes it to a ninth specialist, **On-Chain Intelligence**. This agent provides contextual network-activity evidence and explicitly abstains from LONG/SHORT: mempool congestion is not a standalone price-direction signal. It does not claim exchange-flow attribution.

The older TradingView → receiver → PostgreSQL queue → worker pipeline remains inactive. Kaggle is temporarily disabled; Colab is not an active compute target. TradingView live intake and 24/7 processing remain disabled until a separately approved always-on host is selected.

Forex remains disabled until a broker feed and session calendar are integrated. Current analysis is research-only: no broker orders, no actual account sizing, and normalized reference equity 1 is only for risk-gate geometry.

## TradingView Bitcoin trend-momentum strategy

A Pine Script strategy titled **استراتژی روند-مومنتوم بیت‌کوین** is available at `tradingview/bitcoin_trend_momentum_strategy.pine`. It combines EMA trend structure, RSI/MACD momentum confirmation and ATR-based simulated exits. It is for TradingView backtesting/research only; it does not place live broker orders. See [the usage and safety notes](docs/tradingview-bitcoin-trend-momentum.md).


## Runtime resilience update
Kronos is an optional advisory component. If its source download, model loading, dependency import, or inference fails, the local runner continues with Binance completed OHLCV, the base engine, and the specialist agents; the saved JSON explicitly records whether Kronos was available, disabled, or unavailable. Set `ALVER_ENABLE_KRONOS=false` to skip Kronos. The Kaggle notebook is disabled and non-executable; Colab is inactive during this migration. A missing Kronos forecast is not silently represented as a successful forecast.

## Additional implemented research inputs

- **Binance CVD:** the local runner collects a rolling snapshot of up to 1,000 aggregate trades and passes aggressive-buy/sell pressure to the tenth specialist. It is a limited snapshot, not exchange-wide cumulative volume.
- **Bitcoin on-chain context:** mempool.space is the public fallback; an existing Bitcoin Core node can be used through read-only RPC secrets. Network congestion never independently creates a LONG/SHORT vote.
- **Toobit USDT-M Futures connector:** Toobit is the sole active exchange target. Signed read-only balance, positions, and leverage/mode queries are implemented in `services/local_runner/toobit_futures.py`. Store credentials in local environment variables or a supported secret store. Live order placement is hard-disabled in this release. KuCoin network access is hard-disabled.
- **Three-candle forecast:** the v1.10 timeframe module and tests are present in `src/trading/forecast-timeframes.ts`; the forecast remains advisory, not a probability or guaranteed price path.

## HyperCompute multi-GPU and remote worker

HyperCompute now includes:
- a multi-worker GPU cluster planner with data, tensor and pipeline parallel plans;
- PyTorch distributed/NCCL initialization and an all-reduce connectivity probe;
- an authenticated HTTPS remote-worker client, explicitly enabled by environment configuration;
- a bounded worker server with GPU health checks and allow-listed gpu_info and matrix_multiply tasks;
- worker startup and deployment instructions in docs/hypercompute-remote-gpu.md.

The worker binds to loopback by default and must sit behind a private TLS reverse proxy. The coordinator reports remote GPU availability only after a live authenticated health check. Local execution remains the default. Aggregate VRAM is capacity accounting, not pooled memory; real model parallelism requires compatible GPU nodes, networking, CUDA/ROCm and NCCL.

**Verification boundary:** code and tests have been committed, but GitHub Actions has not yet returned a run for the newest commits. No cloud GPU has been allocated or connected, and distributed execution has not yet been run on real multi-GPU hosts. Do not treat the worker as online until its health check succeeds. Provider credentials and any billing approval remain external prerequisites.


## Portfolio, Risk Control and Paper Trading

The local runner now simulates SILO decisions in a virtual portfolio by default. It records equity, realized/unrealized P&L, fees, open risk, positions and closed trades in `ALVER_OUTPUT_DIR/paper_portfolio.json` (default virtual equity: 10,000 USDT; not a real exchange balance). Default risk limits: 0.5% per trade, 2% aggregate open risk, 2% daily loss, 5% drawdown, five open positions, plus conservative fee/slippage assumptions. Set `ALVER_PAPER_TRADING=false` to disable the simulation. The simulator cannot send real orders. Local output storage persists on the host; back up `ALVER_OUTPUT_DIR` to preserve run history.

The read-only local dashboard is available at `dashboard/index.html` (open it in a browser and import `paper_portfolio.json` from the local `ALVER_OUTPUT_DIR`). It shows virtual equity, P&L, fees, risk, open positions, closed trades and agent/strategy attribution. See `dashboard/README.md`. A hosted multi-user dashboard, authenticated control API and persistent database are not deployed. Live execution remains disabled; no real exchange order can be sent by the research runner.
