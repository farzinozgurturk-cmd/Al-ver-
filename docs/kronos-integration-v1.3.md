# Al ver — three-candle Kronos forecast (v1.7)

## Implemented in source

- FastAPI inference service under services/kronos_api.
- Kronos-small and matching tokenizer loaded through the upstream Kronos Python API.
- Upstream source pinned to commit 67b630e67f6a18c9e9be918d9b4337c960db1e9a.
- Authenticated POST /v1/forecast endpoint.
- Input contract: 400–512 chronological, completed OHLCV candles and exactly three future candle-open timestamps.
- Output contract: exactly three OHLCV forecast candles, model provenance, generation timestamp, warnings and researchOnly=true.
- TypeScript adapter validates symbol, venue, market class/type, interval, input cutoff and exact forecast timestamps.
- Forecast display contract keeps actual and predicted bars in separate series.
- Walk-forward script evaluates OHLC MAE and close-direction accuracy without passing future rows into the model.

## Why future timestamps are supplied by the caller

Crypto markets trade continuously. Forex does not: trading sessions, weekends, holidays and daylight-saving changes affect the next candle-open times. The inference service therefore refuses to invent those timestamps. The market/session adapter must supply the next three valid open times for the selected venue and timeframe.

## Run locally

From the repository root:

    docker build -f services/kronos_api/Dockerfile -t alver-kronos .
    docker run --env-file services/kronos_api/.env -p 8000:8000 alver-kronos

Set KRONOS_API_KEY in the host secret manager. Configure KRONOS_ENDPOINT and KRONOS_API_KEY only in the Al ver server environment. Do not commit real secrets. First inference downloads model weights from Hugging Face.

## Backtest

Prepare a chronological CSV with timestamp, open, high, low, close and volume. Inside the service container, run:

    python backtest.py /data/BTCUSDT-5m.csv --stride 10 --max-windows 100

This reports forecast error only. It is not a trading PnL backtest and does not establish profitability. Run multiple symbols, venues, timeframes and market regimes; later add fee/spread/slippage/funding-aware strategy simulation.

## Still pending before live use

1. Deploy the container and verify model download, hardware, latency and memory.
2. Connect real CCXT crypto feed and MT5 read-only Forex bridge.
3. Generate session-aware future timestamps per instrument/timeframe.
4. Integrate the chart contract into the Floot UI after exporting its original source.
5. Run walk-forward evaluation on actual historical data and record metrics.
6. Paper-trade and compare against naive and existing Al ver baselines.

No orders are sent. Kronos output is probabilistic and sample_count=3 averages generated paths; it is not a calibrated confidence interval or a guarantee of future prices.
