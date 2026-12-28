# Al ver — three-candle Kronos forecast (v1.7)

## Implemented source components

- FastAPI inference service under services/kronos_api.
- Kronos-small model and matching tokenizer loaded through the upstream Kronos Python API.
- Upstream source pinned to commit 67b630e67f6a18c9e9be918d9b4337c960db1e9a.
- Authenticated POST /v1/forecast endpoint.
- Input contract: 400–512 chronological, completed OHLCV candles, explicit historyIsClosed=true and exactly three future candle-open timestamps.
- Output contract: exactly three OHLCV forecast candles, model provenance, generation timestamp, warnings and researchOnly=true.
- TypeScript adapter validates symbol, venue, market class/type, interval, input cutoff and exact forecast timestamps.
- Crypto forecast times are generated from continuous interval lengths; Forex forecast times require a broker/session calendar.
- Forecast display contract separates actual candles from predicted candles.
- Walk-forward script evaluates OHLC MAE and close-direction accuracy without passing future rows into the model.

## Why Forex timestamps come from a session calendar

Crypto markets trade continuously. Forex does not: sessions, weekends, holidays and daylight-saving transitions affect the next candle-open times. The inference service therefore refuses to invent those timestamps. The market/session adapter must supply the next three valid open times.

## Run locally

From the repository root:

    docker build -f services/kronos_api/Dockerfile -t alver-kronos .
    cp services/kronos_api/.env.example services/kronos_api/.env
    # Set KRONOS_API_KEY in .env for local testing only.
    docker run --env-file services/kronos_api/.env -p 8000:8000 alver-kronos

Set production credentials in the hosting provider's secret manager. Configure KRONOS_ENDPOINT and KRONOS_API_KEY only in the Al ver server environment. First inference downloads model weights from Hugging Face.

## Backtest

Prepare a chronological CSV with timestamp, open, high, low, close and volume. Inside the running service container:

    python backtest.py /data/BTCUSDT-5m.csv --stride 10 --max-windows 100

This reports forecast error only. It is not a trading PnL backtest and does not establish profitability. Run multiple symbols, venues, timeframes and market regimes; later add fee/spread/slippage/funding-aware strategy simulation.

## Still pending before live use

1. Deploy the container and verify model download, hardware, latency and memory.
2. Connect real CCXT crypto feed and MT5 read-only Forex bridge.
3. Connect the Forex session-calendar provider and generate three valid future timestamps.
4. Integrate the chart contract into the Floot UI after exporting its original source.
5. Run walk-forward evaluation on actual historical data and record metrics.
6. Paper-trade and compare against naive and existing Al ver baselines.

No orders are sent. Kronos output is probabilistic; sample_count=3 averages generated paths and is not a calibrated confidence interval or a guarantee of future prices.
