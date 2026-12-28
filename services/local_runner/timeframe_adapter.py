"""Map public Binance interval labels to the SILO TypeScript timeframe contract."""

BINANCE_TO_SILO = {"5m": "m5", "1h": "h1", "4h": "h4"}


def to_silo_timeframes(frames: dict) -> dict:
    missing = [interval for interval in BINANCE_TO_SILO if interval not in frames]
    if missing:
        raise ValueError("Missing Binance timeframes: " + ", ".join(missing))
    return {silo_key: frames[interval] for interval, silo_key in BINANCE_TO_SILO.items()}
