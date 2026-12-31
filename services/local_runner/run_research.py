#!/usr/bin/env python3
"""Self-contained, on-demand Al ver research run. No API server or database."""
from __future__ import annotations
import json, os, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests
from timeframe_adapter import to_silo_timeframes

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from hypercore import HyperCompute
from hypercore.policy import enforce_compute_policy

KRONOS_DIR = Path(os.environ.get("KRONOS_SOURCE_DIR", "/tmp/Al-ver-Kronos"))
KRONOS_COMMIT = "67b630e67f6a18c9e9be918d9b4337c960db1e9a"
MODEL_ID = "NeoQuasar/Kronos-small"
TOKENIZER_ID = "NeoQuasar/Kronos-Tokenizer-base"
SPOT_URL = "https://api.binance.com/api/v3/klines"
FUTURES_URL = "https://fapi.binance.com/fapi/v1/klines"
INTERVAL_MS = {"5m": 300_000, "1h": 3_600_000, "4h": 14_400_000}

def get_candles(symbol: str, interval: str, market_type: str, limit: int = 450):
    url = FUTURES_URL if market_type == "perpetual" else SPOT_URL
    response = requests.get(url, params={"symbol": symbol, "interval": interval, "limit": limit}, timeout=30)
    response.raise_for_status()
    rows = response.json()
    now_ms = int(time.time() * 1000)
    rows = [r for r in rows if int(r[6]) < now_ms]  # discard forming candle
    if len(rows) < 400:
        raise RuntimeError(f"Binance returned fewer than 400 completed {interval} candles")
    return [{"time": int(r[0]), "open": float(r[1]), "high": float(r[2]),
             "low": float(r[3]), "close": float(r[4]), "volume": float(r[5])}
            for r in rows[-400:]]

def load_kronos():
    if not KRONOS_DIR.exists():
        subprocess.run(["git", "clone", "https://github.com/shiyu-coder/Kronos.git", str(KRONOS_DIR)], check=True)
    subprocess.run(["git", "-C", str(KRONOS_DIR), "fetch", "--all", "--tags"], check=True)
    subprocess.run(["git", "-C", str(KRONOS_DIR), "checkout", "--detach", KRONOS_COMMIT], check=True)
    sys.path.insert(0, str(KRONOS_DIR))
    import torch
    from huggingface_hub import model_info
    from model import Kronos, KronosPredictor, KronosTokenizer
    # Resolve each public HF model to an immutable commit SHA for this run.
    model_revision = model_info(MODEL_ID).sha
    tokenizer_revision = model_info(TOKENIZER_ID).sha
    tokenizer = KronosTokenizer.from_pretrained(TOKENIZER_ID, revision=tokenizer_revision)
    model = Kronos.from_pretrained(MODEL_ID, revision=model_revision)
    with HyperCompute() as compute:
        accelerator = compute.accelerator
        device = f"cuda:{accelerator.device_index}" if accelerator.available else "cpu"
    predictor = KronosPredictor(model, tokenizer, device=device, max_context=512)
    return predictor, model_revision, tokenizer_revision, device

def forecast(predictor, history, interval, model_revision, tokenizer_revision):
    frame = pd.DataFrame(history)
    x_timestamp = pd.to_datetime(frame.pop("time"), unit="ms", utc=True)
    frame = frame[["open", "high", "low", "close", "volume"]]
    step = INTERVAL_MS[interval]
    future_ms = [history[-1]["time"] + step * n for n in (1, 2, 3)]
    y_timestamp = pd.to_datetime(future_ms, unit="ms", utc=True)
    predicted = predictor.predict(df=frame, x_timestamp=x_timestamp, y_timestamp=y_timestamp,
                                  pred_len=3, T=1.0, top_p=0.9, sample_count=3, verbose=False)
    rows = predicted.reset_index(drop=True).to_dict(orient="records")
    if len(rows) != 3:
        raise RuntimeError("Kronos did not return exactly three candles")
    out = []
    for i, row in enumerate(rows):
        o, h, l, c, v = [float(row[k]) for k in ("open", "high", "low", "close", "volume")]
        if not all(map(lambda x: x == x and abs(x) != float("inf"), (o,h,l,c,v))) or min(o,h,l,c) <= 0:
            raise RuntimeError("Kronos returned invalid OHLCV values")
        out.append({"time": future_ms[i], "open": o, "high": max(h,o,c), "low": min(l,o,c),
                    "close": c, "volume": max(0.0,v)})
    return {"model": MODEL_ID, "modelVersion": model_revision,
            "modelSourceCommit": KRONOS_COMMIT, "tokenizerRevision": tokenizer_revision,
            "symbol": os.environ["ALVER_SYMBOL"].upper(), "venue": "BINANCE",
            "marketClass": "crypto", "marketType": os.environ.get("ALVER_MARKET_TYPE","spot"),
            "interval": interval, "generatedAt": datetime.now(timezone.utc).isoformat(),
            "inputLastCandleTime": history[-1]["time"], "forecast": out,
            "warnings": ["Kronos is advisory; forecast is not a guaranteed price path."],
            "researchOnly": True}


def safe_kronos_forecast(history, interval):
    """Kronos is optional: model/download/inference failures must not kill core SILO."""
    if os.environ.get("ALVER_ENABLE_KRONOS", "true").strip().lower() not in ("1", "true", "yes", "on"):
        return None, {"status": "disabled", "reason": "ALVER_ENABLE_KRONOS is false"}, None
    try:
        predictor, model_rev, tokenizer_rev, device = load_kronos()
        result = forecast(predictor, history, interval, model_rev, tokenizer_rev)
        return result, {"status": "available", "modelRevision": model_rev,
                        "tokenizerRevision": tokenizer_rev}, device
    except Exception as exc:
        return None, {"status": "unavailable", "errorType": type(exc).__name__}, None

def main():
    active_backend = enforce_compute_policy()
    symbol = os.environ.get("ALVER_SYMBOL", "BTCUSDT").upper().replace("/", "")
    os.environ["ALVER_SYMBOL"] = symbol
    market_type = os.environ.get("ALVER_MARKET_TYPE", "spot").lower()
    interval = os.environ.get("ALVER_INTERVAL", "1h").lower()
    if market_type not in ("spot", "perpetual"): raise ValueError("ALVER_MARKET_TYPE must be spot or perpetual")
    if interval not in INTERVAL_MS: raise ValueError("ALVER_INTERVAL must be 5m, 1h or 4h")
    if not symbol.isalnum(): raise ValueError("ALVER_SYMBOL must be a Binance symbol such as BTCUSDT")
    print(f"Fetching Binance {market_type} candles for {symbol} through HyperCompute...")
    with HyperCompute() as compute:
        jobs = {tf: compute.submit(get_candles, symbol, tf, market_type)
                for tf in ("5m", "1h", "4h")}
        raw_frames = {tf: jobs[tf].result() for tf in ("5m", "1h", "4h")}
        hypercompute_status = compute.status()
    frames = to_silo_timeframes(raw_frames)
    history = raw_frames[interval]
    print("Attempting optional local Kronos forecast...")
    kforecast, kronos_status, device = safe_kronos_forecast(history, interval)
    if kforecast is None:
        print("Kronos unavailable/disabled; continuing with core SILO and other specialists.")
    else:
        print("Kronos forecast completed.")
    from onchain_data import collect_onchain_context
    from cvd_data import collect_cvd
    from orderflow_data import collect_orderflow
    print("Collecting read-only Bitcoin network context...")
    onchain_evidence = collect_onchain_context()
    print("Collecting free Binance raw-trade CVD...")
    try:
        cvd_evidence = collect_cvd(symbol, market_type)
    except Exception as exc:
        cvd_evidence = {"provider": "Binance public aggregate trades", "symbol": symbol,
                        "marketType": market_type, "status": "unavailable", "windowTrades": 0,
                        "takerBuyQuote": 0, "takerSellQuote": 0, "deltaQuote": 0,
                        "deltaPercent": 0, "signal": "BALANCED",
                        "observedAt": datetime.now(timezone.utc).isoformat(),
                        "limitations": ["CVD fetch failed; other SILO analysis continues."],
                        "warnings": [type(exc).__name__]}
    print("Collecting Binance order flow and derivatives context...")
    try:
        orderflow_evidence = collect_orderflow(symbol, market_type)
    except Exception as exc:
        orderflow_evidence = {"provider": "Binance public market data", "symbol": symbol,
                              "marketType": market_type, "status": "unavailable",
                              "observedAt": datetime.now(timezone.utc).isoformat(),
                              "warnings": ["Order Flow fetch failed; other SILO analysis continues.", type(exc).__name__]}
    payload = {"symbol": symbol, "venue":"BINANCE", "marketType":market_type,
               "interval":interval, "timeframes":frames, "kronosForecast":kforecast,
               "onchainEvidence": onchain_evidence, "cvdEvidence": cvd_evidence, "orderflowEvidence": orderflow_evidence,
               "provenance":{"marketDataSource":"Binance public "+market_type+" OHLCV",
                 "kronosStatus":kronos_status,
                 "kronosSourceCommit":KRONOS_COMMIT if kforecast else None,
                 "kronosModelRevision":kforecast.get("modelVersion") if kforecast else None,
                 "kronosTokenizerRevision":kforecast.get("tokenizerRevision") if kforecast else None,
                 "device":device,"cvdSource":"Binance public aggregate trades",
                 "dataFetchedAt":datetime.now(timezone.utc).isoformat(),
                 "hypercompute":hypercompute_status,"activeComputeBackend":active_backend}}
    cmd = ["npx", "--yes", "tsx", str(ROOT / "scripts/silo_local_runner.ts")]
    result = subprocess.run(cmd, input=json.dumps(payload), text=True, capture_output=True, cwd=ROOT)
    if result.returncode:
        raise RuntimeError("SILO TypeScript runner failed: " + result.stderr[-4000:])
    output = json.loads(result.stdout)
    out_dir = Path(os.environ.get("ALVER_OUTPUT_DIR", str(Path.cwd() / "alver_output")))
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    json_path = out_dir / f"alver_{symbol}_{interval}_{stamp}.json"
    json_path.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    csv_path = None
    if kforecast is not None:
        csv_path = out_dir / f"alver_{symbol}_{interval}_{stamp}_forecast.csv"
        pd.DataFrame(kforecast["forecast"]).to_csv(csv_path, index=False)
    print(json.dumps({"result":output["silo"]["decision"],"score":output["silo"]["score"],
                      "engineDirection":output["engine"]["direction"],
                      "specialists":len(output["silo"]["specialistAgents"]),
                      "activeSpecialists":sum(a["status"]=="active" for a in output["silo"]["specialistAgents"]),
                      "kronos":kronos_status,
                      "json":str(json_path),"forecast_csv":str(csv_path) if csv_path else None,
                      "researchOnly":True,"executionEnabled":False}, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
