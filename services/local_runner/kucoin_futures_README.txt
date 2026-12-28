KuCoin connection quick start:
1. Add KUCOIN_API_KEY, KUCOIN_API_SECRET, KUCOIN_API_PASSPHRASE as Kaggle/Colab Secrets.
2. Start with a General/read-only API key only; no Futures order permission, no withdrawal, no transfer.
3. Run: python services/local_runner/kucoin_futures.py status
4. Run unit tests: python -m unittest services/local_runner/test_kucoin_futures.py
5. Live orders remain disabled unless separately approved and double-gated.
See docs/kucoin-futures-connector.md.
