# Al ver signal engine — v1.1

## Implemented
- Deterministic multi-timeframe analysis for 5m, 1h and 4h candles.
- EMA 9/21 trigger on 5m; EMA 20/50 trend filter on 1h and 4h.
- RSI(14), ATR(14), and relative-volume checks.
- Explainable 0–100 rule score and a configurable minimum entry score.
- ATR-based stop and 1R/2R/3R target levels.
- Position sizing from account equity and a per-trade risk limit capped at 1%.

## Safety defaults
- Default risk is 0.5% of account equity; maximum configurable risk is 1%.
- If higher timeframes disagree, the engine returns FLAT.
- No order placement, exchange credentials, leverage, or wallet access exists in this module.
- A FLAT result means no trade; do not force an entry.

## Required next integration
1. Add trusted live market-data adapters for each instrument.
2. Normalize provider candles into the Candle interface (ascending timestamps).
3. Add symbol metadata: tick size, contract multiplier, quote currency, lot step and minimum order size.
4. Backtest with fees, spread, slippage, funding and realistic fills.
5. Run paper trading and compare signal outcomes before any live execution.

## Important sizing limitation
positionUnits is a raw linear risk-per-price-unit estimate. It is not yet a broker-ready lot size. Futures, CFDs, FX and metals require the instrument's contract multiplier and tick value before order sizing can be used.

## Supported initial watchlist
BTC, ETH, LTC, major crypto pairs, XAU/USD, XAG/USD, WTI and Brent can use the engine once valid candle feeds are connected. This file does not claim that those live feeds are already connected.
