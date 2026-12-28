"""Al ver Kronos inference API — exactly three future candles, research-only."""
from __future__ import annotations
import os, secrets, threading, math
from datetime import datetime, timezone
from functools import lru_cache
from typing import Literal
import pandas as pd
import torch
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

MODEL_ID = os.getenv("KRONOS_MODEL_ID", "NeoQuasar/Kronos-small")
TOKENIZER_ID = os.getenv("KRONOS_TOKENIZER_ID", "NeoQuasar/Kronos-Tokenizer-base")
MODEL_REVISION = os.getenv("KRONOS_MODEL_REVISION", "")
DEVICE_SETTING = os.getenv("KRONOS_DEVICE", "auto")
MODEL_GIT_COMMIT = os.getenv("KRONOS_GIT_COMMIT", "67b630e67f6a18c9e9be918d9b4337c960db1e9a")
LOOKBACK_MIN, LOOKBACK_MAX, PREDICTION_LENGTH = 400, 512, 3

app = FastAPI(title="Al ver Kronos Forecast API", version="1.7.0")
_inference_lock = threading.Lock()

class Candle(BaseModel):
    time: int = Field(gt=0, description="Unix milliseconds, candle open time")
    open: float = Field(gt=0)
    high: float = Field(gt=0)
    low: float = Field(gt=0)
    close: float = Field(gt=0)
    volume: float = Field(ge=0)

class ForecastRequest(BaseModel):
    symbol: str = Field(min_length=1, max_length=80)
    venue: str = Field(min_length=1, max_length=80)
    marketType: Literal["spot", "perpetual", "cfd"]
    marketClass: Literal["crypto", "forex"]
    interval: str = Field(min_length=1, max_length=16)
    history: list[Candle] = Field(min_length=LOOKBACK_MIN, max_length=LOOKBACK_MAX)
    historyIsClosed: Literal[True]
    futureTimestamps: list[int] = Field(min_length=3, max_length=3)
    predictionLength: Literal[3] = 3

class ForecastResponse(BaseModel):
    model: str
    modelVersion: str
    modelSourceCommit: str
    symbol: str
    venue: str
    marketType: str
    marketClass: str
    interval: str
    generatedAt: str
    inputLastCandleTime: int
    forecast: list[Candle]
    warnings: list[str]
    researchOnly: Literal[True] = True

def _validate_request(data: ForecastRequest) -> None:
    if data.marketClass == "crypto" and data.marketType == "cfd":
        raise HTTPException(422, "Crypto marketType must be spot or perpetual")
    if data.marketClass == "forex" and data.marketType != "cfd":
        raise HTTPException(422, "Forex marketType must be cfd")
    candles = data.history
    for i, candle in enumerate(candles):
        if not all(math.isfinite(v) for v in (candle.open, candle.high, candle.low, candle.close, candle.volume)):
            raise HTTPException(422, "History contains non-finite OHLCV values")
        if candle.high < max(candle.open, candle.close, candle.low):
            raise HTTPException(422, "History contains an invalid candle high")
        if candle.low > min(candle.open, candle.close, candle.high):
            raise HTTPException(422, "History contains an invalid candle low")
        if i and candle.time <= candles[i - 1].time:
            raise HTTPException(422, "History timestamps must be strictly increasing")
    future = data.futureTimestamps
    if any(t <= candles[-1].time for t in future):
        raise HTTPException(422, "All future timestamps must follow the last input candle")
    if future != sorted(future) or len(set(future)) != PREDICTION_LENGTH:
        raise HTTPException(422, "Future timestamps must be unique and chronological")
    # Caller supplies session-aware timestamps; do not invent Forex weekend/holiday bars.

def _device() -> str | None:
    if DEVICE_SETTING != "auto":
        return DEVICE_SETTING
    if torch.cuda.is_available():
        return "cuda:0"
    if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        return "mps"
    return "cpu"

@lru_cache(maxsize=1)
def load_predictor():
    """Load once per worker. Hugging Face model files download on first use."""
    try:
        from model import Kronos, KronosPredictor, KronosTokenizer
    except Exception as exc:
        raise RuntimeError("Kronos source package is unavailable in this container") from exc
    kwargs = {"revision": MODEL_REVISION} if MODEL_REVISION else {}
    tokenizer = KronosTokenizer.from_pretrained(TOKENIZER_ID, **kwargs)
    model = Kronos.from_pretrained(MODEL_ID, **kwargs)
    return KronosPredictor(model, tokenizer, device=_device(), max_context=LOOKBACK_MAX)

def _predict(history: list[Candle], future_timestamps: list[int]):
    predictor = load_predictor()
    frame = pd.DataFrame([c.model_dump() for c in history])
    x_timestamp = pd.to_datetime(frame.pop("time"), unit="ms", utc=True)
    frame = frame[["open", "high", "low", "close", "volume"]]
    y_timestamp = pd.to_datetime(future_timestamps, unit="ms", utc=True)
    with _inference_lock:
        return predictor.predict(df=frame, x_timestamp=x_timestamp, y_timestamp=y_timestamp,
            pred_len=PREDICTION_LENGTH, T=1.0, top_p=0.9, sample_count=3, verbose=False)

@app.get("/health")
def health():
    return {"status": "ok", "modelLoaded": load_predictor.cache_info().currsize > 0}

@app.post("/v1/forecast", response_model=ForecastResponse)
def forecast(data: ForecastRequest, authorization: str | None = Header(default=None)):
    configured_key = os.getenv("KRONOS_API_KEY", "")
    if not configured_key:
        raise HTTPException(503, "Inference API is not configured")
    supplied = authorization or ""
    if not supplied.startswith("Bearer ") or not secrets.compare_digest(supplied[7:], configured_key):
        raise HTTPException(401, "Unauthorized")
    _validate_request(data)
    try:
        predicted = _predict(data.history, data.futureTimestamps)
        rows = predicted.reset_index(drop=True).to_dict(orient="records")
        if len(rows) != PREDICTION_LENGTH:
            raise ValueError("Model returned an unexpected forecast length")
        candles, warnings = [], []
        for i, row in enumerate(rows):
            values = [float(row[k]) for k in ("open", "high", "low", "close", "volume")]
            if not all(math.isfinite(v) for v in values):
                raise ValueError("Model returned non-finite OHLCV values")
            open_, high, low, close, volume = values
            if min(open_, high, low, close) <= 0:
                raise ValueError("Model returned a non-positive price")
            fixed_high, fixed_low = max(high, open_, close), min(low, open_, close)
            if fixed_high != high or fixed_low != low:
                warnings.append(f"Candle {i + 1}: wick bounds normalized to contain open/close")
            candles.append(Candle(time=data.futureTimestamps[i], open=open_, high=fixed_high,
                low=fixed_low, close=close, volume=max(0.0, volume)))
        return ForecastResponse(model=MODEL_ID, modelVersion=MODEL_REVISION or "Hugging Face default revision",
            modelSourceCommit=MODEL_GIT_COMMIT, symbol=data.symbol, venue=data.venue,
            marketType=data.marketType, marketClass=data.marketClass, interval=data.interval,
            generatedAt=datetime.now(timezone.utc).isoformat(),
            inputLastCandleTime=data.history[-1].time, forecast=candles, warnings=warnings)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(500, "Kronos inference failed; inspect server logs") from exc
