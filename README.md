## Three-part operating architecture — GitHub + Kaggle + Google Colab

- **GitHub:** source of truth, version control, CI checks, change history and research artifacts.
- **Kaggle:** primary on-demand compute for crypto market research and Kronos experiments.
- **Google Colab:** secondary/fallback compute using the same research code and input/output contract.

**Railway is paused and is not part of the active architecture.** No Railway service, database, domain, deployment, paid plan or credit usage is authorized. Codespaces is not part of this three-part runtime.

## Current SILO pipeline status

The SILO coordinator and specialist agents are in the repository. The active local runner executes candles, Kronos and SILO directly in Kaggle/Colab without PostgreSQL, a hosted SILO API or a hosted Kronos endpoint. It also collects read-only Bitcoin network context (mempool pressure, fee estimates and recent block activity) through mempool.space and passes it to a ninth specialist, **On-Chain Intelligence**. This agent provides contextual network-activity evidence and explicitly abstains from LONG/SHORT: mempool congestion is not a standalone price-direction signal. It does not claim exchange-flow attribution.

The older TradingView → receiver → PostgreSQL queue → worker pipeline remains inactive. Kaggle and Colab are on-demand sessions, not always-on public webhook/API hosts. TradingView live intake and 24/7 processing remain disabled until a separately approved always-on host is selected.

Forex remains disabled until a broker feed and session calendar are integrated. Current analysis is research-only: no broker orders, no actual account sizing, and normalized reference equity 1 is only for risk-gate geometry.

## TradingView Bitcoin trend-momentum strategy

A Pine Script strategy titled **استراتژی روند-مومنتوم بیت‌کوین** is available at `tradingview/bitcoin_trend_momentum_strategy.pine`. It combines EMA trend structure, RSI/MACD momentum confirmation and ATR-based simulated exits. It is for TradingView backtesting/research only; it does not place live broker orders. See [the usage and safety notes](docs/tradingview-bitcoin-trend-momentum.md).


## Runtime resilience update
Kronos is an optional advisory component. If its source download, model loading, dependency import, or inference fails, the local runner continues with Binance completed OHLCV, the base engine, and the specialist agents; the saved JSON explicitly records whether Kronos was available, disabled, or unavailable. Set `ALVER_ENABLE_KRONOS=false` to skip Kronos. The Kaggle and Colab notebooks now default the forecast timeframe to `1h`, fetch and fast-forward to the latest `origin/main`, and do not install/clone Kronos in a mandatory setup cell. A missing Kronos forecast is not silently represented as a successful forecast.
