# Al ver — Kronos three-candle forecast across seven timeframes (v1.10)

The v1.10 scheduling contract supports exactly these intervals:

- Monthly: `1M`
- Daily: `1d`
- Four-hour: `4h`
- One-hour: `1h`
- Fifteen-minute: `15m`
- Five-minute: `5m`
- One-minute: `1m`

For each selected interval, the caller supplies 400–512 completed historical OHLCV candles and Kronos returns exactly the next three forecast candles. Each interval is a separate inference request with its own matching history; do not mix candles from different intervals.

Crypto timestamps are continuous. Fixed intervals use their exact duration. Monthly candles use calendar-month boundaries (first day at 00:00 UTC), not a 30-day approximation.

Forex timestamps must come from a session-aware calendar so weekends, holidays and daylight-saving transitions are respected. The forecast scheduler rejects missing, duplicate, non-increasing or invalid future timestamps.

This change adds the timeframe scheduling contract and tests. It does not claim the inference container is deployed, live market feeds are connected, the seven intervals have been backtested on real data, or the Floot chart UI is integrated. Forecasts remain research-only; no orders are placed.
