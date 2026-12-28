# Al ver

Al ver is a dual-market research and trading-analysis project for **Forex and Crypto**, coordinated by SILO.

## Current implementation

- src/trading/engine.ts: deterministic 5m/1h/4h signal engine with EMA/RSI/ATR and risk-plan foundation.
- src/trading/silo.ts: central deterministic coordinator; weighted specialist consensus and LONG/SHORT/NO_TRADE decisions.
- src/trading/chaingpt.ts: server-side ChainGPT AI Signal API adapter.
- src/trading/chaingpt-normalizer.ts: strict fresh-signal and exact-crypto-symbol normalization for SILO.
- src/trading/chaingpt-silo.ts: server-side fetch → normalize → SILO orchestration; fails closed when ChainGPT is unavailable.
- src/trading/kronos.ts: server-side adapter for exactly three Kronos forecast candles (400–512 historical bars).
- services/kronos_api/: FastAPI inference service, pinned upstream Kronos source, container recipe and walk-forward OHLC evaluation script.
- src/trading/forecast-display.ts: chart-ready separation of observed candles from the three forecast candles.
- src/trading/forecast-times.ts: continuous Crypto timestamps and session-calendar-based Forex timestamps.
- Implementation and deployment plan: docs/three-candle-forecast-v1.7.md.
- src/trading/market-data.ts: read-only dual-market data boundary; CCXT-compatible crypto feed and authenticated MT5 read-only bridge client; news/calendar provider interfaces.
- src/trading/learning.ts: separate Forex/Crypto outcome metrics and review gate; no automatic live strategy changes.
- src/trading/tradingview.ts: validates TradingView webhook alerts as research-only inputs; no order placement.

## ChainGPT to SILO — v1.8

ChainGPT AI Signal records are normalized as low-weight, instrument-level crypto sentiment only. The API does not provide reliable venue/timeframe attribution or calibrated per-signal confidence, so SILO does not treat these records as candle forecasts. Stale, future-dated, conflicting, or non-matching signals are rejected/abstained. Forex is excluded. See `docs/chaingpt-silo-v1.8.md`.

The server-side orchestration source is committed, but the live API call still requires a ChainGPT key in the backend secret manager. It has not yet been connected to the Floot runtime or validated against a live ChainGPT account.

## Three-candle forecast — v1.7

Kronos-small is wrapped by a FastAPI service. The service accepts 400–512 completed OHLCV candles and three future candle-open timestamps, then returns exactly three OHLCV forecasts. The timestamps are supplied by the market-data/session layer so Forex weekends, holidays and daylight-saving transitions are not guessed.

The chart contract marks observed and forecast candles separately. The actual Floot chart integration remains pending because the original Floot application source has not yet been exported into this repository.

## Market separation

- Forex: MT5 candles, economic calendar and news. Requires a deployed MT5 read-only bridge and configured news/calendar provider.
- Crypto: CCXT-compatible exchange data for spot/perpetual markets; OHLCV and optional order book, funding and open interest depending on venue support.
- Keep symbols, venue identity, contract metadata, risk, strategy versions and learning records separate for each market class.

## Deployment status

The Kronos service source and Dockerfile are committed but **not deployed**. Deployment requires a private container host, Hugging Face model access, server-side KRONOS_API_KEY, HTTPS, and configuration of the endpoint/key in the Al ver backend. No live inference, historical accuracy result or profitability result is claimed.

The repository does not yet contain the original Floot app source. Existing adapters are not connected to its UI/backend or live market feeds.

## Versioning

- 1.0 initial repository baseline
- 1.1 standalone multi-timeframe signal engine
- 1.2 ChainGPT secondary analyst adapter
- 1.3 Kronos adapter contract
- 1.4 SILO central decision coordinator
- 1.5 dual-market Forex/Crypto data and learning foundations
- 1.6 TradingView alert intake and MT5 deployment guide
- 1.7 Kronos three-candle inference service and forecast chart contract
- 1.8 ChainGPT sentiment normalization and SILO orchestration

## Safety

All forecasts are research-only. No order placement is implemented. A model forecast is not a guaranteed future price or calibrated confidence interval. Validate with chronological walk-forward data and paper trading before considering any strategy use. Never expose API keys or MT5 credentials to the client. Never use raw positionUnits as broker lots without contract metadata.


## v1.9 — specialist agents and trading foundations

- `src/trading/silo-v19.ts`: integrated coordinator that runs the base SILO consensus plus all eight specialist agents on each evaluation; Risk can veto a trade.
- `src/trading/specialist-agents.ts`: eight callable specialist reports — trend, momentum, volume, volatility, FVG, Gold, News and Risk. Risk may veto; research agents cannot force a trade.
- `src/trading/risk-manager.ts`: contract-aware position sizing with a hard maximum 1% risk cap.
- `src/trading/trade-manager.ts`: partial exits, stop handling and trade lifecycle state transitions.
- `src/trading/backtest.ts`: chronological OHLC backtest harness with fees/slippage and conservative stop-first handling.
- `src/trading/paper-trading.ts`: simulated in-memory paper broker.
- `src/trading/strategy-review.ts`: candidate review gate; no automatic strategy promotion.
- `src/trading/automation.ts`: non-overlapping research scheduler; no order execution.
- `src/trading/api-gateway.ts`, `observability.ts`, `storage-ports.ts`: security, monitoring and persistence boundaries.
- `src/trading/dashboard.ts`: dashboard view-model contracts; existing forecast display remains the three-candle data contract.
- `db/migrations/001_alver_journal.sql`: additive PostgreSQL journal schema.

This v1.9 source implementation was merged into main after successful TypeScript checks and component tests (GitHub Actions run 52355507244). It is not deployed or connected to the running Floot application. PostgreSQL/Redis, market providers, MT5 bridge, news/calendar provider, Kronos hosting, persistent scheduler, dashboard rendering in Floot and paper-trading validation still require configuration/deployment. The paper broker is in-memory simulation only; the gateway's rate-limit state is single-process. No live broker order execution is included.


## TradingView webhook receiver — v1.15

- A Node.js 22 receiver is available at `services/tradingview_webhook/`.
- It validates the TradingView token, alert identity, direction, price and freshness; enforces request-size/rate limits; and forwards only to a configured HTTPS SILO ingestion URL.
- The receiver returns HTTP 202 only after the downstream SILO endpoint accepts the alert. It is research-only and cannot place orders.
- Automated receiver tests: [GitHub Actions](https://github.com/farzinozgurturk-cmd/Al-ver-/actions/workflows/tradingview-webhook-checks.yml).
- **Not live yet:** no SILO HTTP ingestion route is deployed, no public HTTPS webhook URL exists, and no TradingView alert has been configured. Do not enter a webhook URL in TradingView until deployment and an end-to-end test are complete.
