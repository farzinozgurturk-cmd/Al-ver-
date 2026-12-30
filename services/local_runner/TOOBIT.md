# Toobit public market data

Al ver includes an optional **public, read-only** Toobit data client at
`services/local_runner/toobit_public.py`.

## What it reads
- Spot symbol price and OHLCV candles.
- USDT perpetual mark price and funding rate.
- Exchange server time for clock sanity checks.

## Run
```bash
python services/local_runner/toobit_public.py spot --symbol BTCUSDT --interval 1h --limit 200
python services/local_runner/toobit_public.py futures --symbol BTC-SWAP-USDT
```

Install the runner's existing `requests` dependency if it is not already present.

## Security and scope
- Public endpoints only; no API key or secret is used.
- No account balance, positions, order placement/cancellation, transfers, or withdrawals.
- This is market-data ingestion only, not a connected trading account and not an execution adapter.
- Toobit's public API availability and terms remain subject to the exchange's regional eligibility rules. Do not use VPNs, false identity details, or another person's account to bypass restrictions.
- No live or test orders are sent by this module.
