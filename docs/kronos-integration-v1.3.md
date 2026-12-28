# Kronos integration — Al ver v1.3 foundation

## Decision

Integrate the official open-source Kronos model as a **secondary, research-only candle forecaster**. Keep the existing deterministic Al ver engine and ChainGPT adapter independent. Kronos must not replace either one and must never trigger an exchange order.

Official model repository: https://github.com/shiyu-coder/Kronos  
Paper: https://arxiv.org/abs/2508.02739

## What is committed

- `src/trading/kronos.ts`: server-side HTTP client for a separately hosted Kronos inference service.
- Strict input/output validation for OHLCV candles, chronological order, market identity, forecast length and model provenance.
- HTTPS required except localhost; bearer credentials are supplied at runtime and must remain in server secrets.
- This is an adapter contract, **not** the Kronos model runtime. Model weights, Python dependencies, hosting, and the service implementation are not included or claimed to be running.

## Model facts and deployment choice

The upstream project provides Kronos-mini, Kronos-small and Kronos-base pretrained checkpoints. The upstream README documents a Python `KronosPredictor` workflow and a maximum context of 512 for small/base; mini uses a 2,048-token tokenizer context. Start deployment evaluation with Kronos-small on CPU/GPU availability and benchmark latency/memory before choosing a production checkpoint. The upstream model is designed for financial K-line OHLCV sequences and outputs forecast K-line sequences; it is not connected to Bitcoin Core or a Bitcoin consensus process.

## Inference service contract

The adapter expects a private service endpoint accepting:

```http
POST /v1/forecast
Authorization: Bearer <server-secret>
Content-Type: application/json
```

Request fields:
- `symbol`, `venue`, `marketType` (`spot` or `perpetual`), `interval`
- `history`: chronological completed OHLCV candles, Unix-millisecond open timestamps
- `predictionLength`: 1–256

Response fields:
- `model`, `modelVersion`, `generatedAt`
- echoed `symbol`, `venue`, `marketType`, `interval`
- `inputLastCandleTime`
- `forecast`: exactly the requested number of chronological OHLCV candles

The Python service must map these fields to the official `KronosPredictor` inputs (`df`, `x_timestamp`, `y_timestamp`, `pred_len`) and preserve the venue/timeframe identity. Do not mix exchange candles, spot and perpetual data, or incomplete candles.

## Backtest protocol — required before trusting forecasts

1. Capture each forecast with generation timestamp and immutable input-candle cutoff **before** future candles exist.
2. Use chronological walk-forward evaluation; never shuffle time series or leak future data into preprocessing.
3. Compare Kronos, Al ver v1.1 baseline, ChainGPT where available, and naive baselines on the same venue, symbol, market type, timeframe and evaluation windows.
4. Evaluate forecast OHLC errors (MAE; percentage error where numerically safe), close-return direction, high/low range coverage, and calibration across repeated forecast samples where supported.
5. Separately simulate a predeclared trading rule with fees, spread, slippage and perpetual funding. Report expectancy, profit factor, max drawdown, turnover and trade count.
6. Include out-of-sample and multiple market regimes. Keep a no-trade outcome when forecasts disagree or validation is insufficient.
7. Do not tune thresholds on the final test period. Record dataset provenance, model/checkpoint version and all configuration values.

## Acceptance gates

- First: reproducible inference and schema tests.
- Second: historical walk-forward backtest with no look-ahead leakage.
- Third: paper trading and comparison against the existing baseline.
- Only after documented improvement and explicit review may Kronos influence a combined research score. It remains advisory; no automatic execution is authorized.

## Current status

The TypeScript adapter and this integration specification are committed. The inference service is not deployed, no live model call has been made, and no accuracy/backtest result is claimed. Floot UI integration is also pending because the original Floot application source has not yet been exported to this repository.
