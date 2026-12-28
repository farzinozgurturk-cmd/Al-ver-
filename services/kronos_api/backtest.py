"""Chronological three-candle OHLC forecast evaluation; not a trading PnL backtest."""
from __future__ import annotations
import argparse, json
from pathlib import Path
import pandas as pd
from main import PREDICTION_LENGTH, MODEL_ID, MODEL_GIT_COMMIT, load_predictor, _inference_lock

def _predict(history, future_times):
    predictor = load_predictor()
    df = pd.DataFrame(history)
    x_timestamp = pd.to_datetime(df.pop("time"), unit="ms", utc=True)
    y_timestamp = pd.to_datetime(future_times, unit="ms", utc=True)
    with _inference_lock:
        return predictor.predict(df=df[["open", "high", "low", "close", "volume"]],
            x_timestamp=x_timestamp, y_timestamp=y_timestamp, pred_len=PREDICTION_LENGTH,
            T=1.0, top_p=0.9, sample_count=1, verbose=False)

def evaluate(csv_path: str, output_path: str, lookback: int = 400, stride: int = 10, max_windows: int = 100):
    if stride < 1 or max_windows < 1: raise ValueError("stride and max_windows must be positive")
    frame = pd.read_csv(csv_path)
    required = {"timestamp", "open", "high", "low", "close", "volume"}
    missing = required - set(frame.columns)
    if missing: raise ValueError(f"CSV missing columns: {sorted(missing)}")
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True)
    frame = frame.sort_values("timestamp").drop_duplicates("timestamp").reset_index(drop=True)
    if lookback < 400 or lookback > 512: raise ValueError("lookback must be from 400 to 512")
    if len(frame) < lookback + PREDICTION_LENGTH: raise ValueError("Not enough rows for one walk-forward window")
    load_predictor()
    records = []
    starts = list(range(lookback, len(frame) - PREDICTION_LENGTH + 1, stride))[:max_windows]
    for end in starts:
        past, future = frame.iloc[end-lookback:end], frame.iloc[end:end+PREDICTION_LENGTH]
        history = [{"time": int(r.timestamp.value // 1_000_000), "open": float(r.open),
            "high": float(r.high), "low": float(r.low), "close": float(r.close), "volume": float(r.volume)}
            for r in past.itertuples(index=False)]
        future_times = [int(x.value // 1_000_000) for x in future["timestamp"]]
        predicted = _predict(history, future_times)
        for step in range(PREDICTION_LENGTH):
            p, a = predicted.iloc[step], future.iloc[step]
            records.append({"windowEnd": end, "step": step+1,
                "actual": {k: float(a[k]) for k in ("open","high","low","close")},
                "predicted": {k: float(p[k]) for k in ("open","high","low","close")}})
    errors = {k: [] for k in ("open","high","low","close")}
    hits = []
    for r in records:
        for k in errors: errors[k].append(abs(r["predicted"][k]-r["actual"][k]))
        prev = float(frame.iloc[r["windowEnd"]-1]["close"])
        actual_move, predicted_move = r["actual"]["close"]-prev, r["predicted"]["close"]-prev
        hits.append((actual_move == 0 and predicted_move == 0) or actual_move*predicted_move > 0)
    metrics = {"model":MODEL_ID, "modelSourceCommit":MODEL_GIT_COMMIT,
        "windows":len(starts), "forecastCandles":len(records),
        "mae":{k:sum(v)/len(v) if v else None for k,v in errors.items()},
        "closeDirectionAccuracy":sum(hits)/len(hits) if hits else None,
        "method":"chronological walk-forward; future rows are not passed into each prediction",
        "note":"Forecast accuracy only; not a fee-adjusted trading strategy or profitability result."}
    Path(output_path).write_text(json.dumps({"metrics":metrics,"samples":records},indent=2))
    return metrics

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("csv")
    parser.add_argument("--output",default="kronos-backtest.json")
    parser.add_argument("--lookback",type=int,default=400)
    parser.add_argument("--stride",type=int,default=10)
    parser.add_argument("--max-windows",type=int,default=100)
    args=parser.parse_args()
    print(json.dumps(evaluate(args.csv,args.output,args.lookback,args.stride,args.max_windows),indent=2))
