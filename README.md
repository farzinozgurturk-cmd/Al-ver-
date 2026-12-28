# Al ver

Al ver is a dual-market research and trading-analysis project for **Forex and Crypto**, coordinated by SILO.

## Current implementation

- `src/trading/engine.ts`: deterministic 5m/1h/4h signal engine with EMA/RSI/ATR and risk-plan foundation.
- `src/trading/silo.ts`: central deterministic coordinator; weighted specialist consensus and LONG/SHORT/NO_TRADE decisions.
- `src/trading/chaingpt.ts`: server-side ChainGPT AI Signal API adapter foundation.
- `src/trading/kronos.ts`: server-side contract for a separately hosted Kronos inference service.
- `src/trading/market-data.ts`: read-only dual-market data boundary; CCXT-compatible crypto feed and authenticated MT5 read-only bridge client; news/calendar provider interfaces.
- `src/trading/learning.ts`: separate Forex/Crypto outcome metrics and review gate; no automatic live strategy changes.
- `src/trading/tradingview.ts`: validates and normalizes TradingView webhook alerts as research-only inputs; no order placement.
- MT5/TradingView deployment and broker eligibility: `docs/mt5-tradingview-setup-v1.6.md`.
- Dual-market architecture: `docs/silo-v1.5-dual-market.md`.

## Market separation

- **Forex:** MT5 candles, economic calendar and news. Requires a separately deployed read-only MT5 bridge and configured news/calendar provider.
- **Crypto:** CCXT-compatible exchange data for spot/perpetual markets; OHLCV and optional order book, funding and open interest depending on venue support.
- Keep symbols, venue identity, contract metadata, risk, strategy versions and learning records separate for each market class.

## Existing application

The working application remains in Floot:
- Floot project ID: `deab792b-23f1-4f8b-aefd-db627c8c5613`
- Its original application source has not yet been exported into this repository.
- The code here has not yet been integrated into the Floot UI/backend or connected to deployed live feeds.

## Versioning

- `1.0` — initial repository baseline
- `1.1` — standalone multi-timeframe signal engine
- `1.2` — ChainGPT secondary analyst adapter
- `1.3` — Kronos secondary analyst adapter contract
- `1.4` — SILO central decision coordinator
- `1.5` — dual-market Forex/Crypto data and learning foundations
- `1.6` — TradingView alert intake and MT5/TradingView deployment guide

## Safety

All outputs are research-only. No order placement is implemented. Never expose API keys or MT5 credentials to the client. Never use raw `positionUnits` as broker lots without contract metadata. Backtest with realistic fees, spread, slippage and funding, then paper-trade before considering any live execution.
