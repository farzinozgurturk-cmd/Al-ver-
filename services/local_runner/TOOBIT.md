# Al ver — Toobit exchange connector

Toobit is the sole active exchange integration target. KuCoin is disabled.

## Credentials
Store `TOOBIT_API_KEY` and `TOOBIT_SECRET_KEY` only in Kaggle Secrets or Colab Secrets. Never put keys in notebooks, source files, GitHub, or ChatGPT. Start with a Toobit API key restricted to read-only account access; do not enable withdrawals or transfers.

## Current implementation
- HMAC-SHA256 signed requests using the documented `X-BB-APIKEY` header.
- Read-only futures balance, current positions, and leverage/position-mode queries.
- Toobit USDT-M contract symbols use `BTC-SWAP-USDT` format.
- Order field validation is implemented, but actual order placement is hard-disabled in code. No live order is sent.
- No withdrawal, transfer, leverage-change, or margin-change method is exposed.

## Validation
Run `python -m unittest services/local_runner/test_toobit_futures.py` from repository root, or run the local runner test workflow. A dedicated external Toobit sandbox is not currently offered, so authenticated testing must remain read-only until separately approved.
