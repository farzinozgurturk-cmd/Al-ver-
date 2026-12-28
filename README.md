## Four-part operating architecture — Kaggle + Railway + Colab + Codespaces

- **Kaggle:** primary on-demand AI/research worker for Kronos; not a guaranteed 24/7 host.
- **Railway:** intended always-on host for SILO APIs, TradingView receiver and PostgreSQL durable queue.
- **Google Colab:** secondary compute/fallback using the same worker contract.
- **GitHub Codespaces:** development, debugging and tests.

GitHub is the source of truth and audit history. Core SILO must continue operating if Kaggle or Colab disconnects.

### SILO → Kaggle → Kronos → SILO pipeline

The SILO API and PostgreSQL queue are implemented under `services/silo_api/`. The Kaggle worker is in `services/kaggle_worker/worker.py`, with launch notebook `notebooks/kaggle_silo_worker.ipynb`. It fetches closed Binance crypto candles for 5m/1h/4h, requests a three-candle Kronos forecast, and returns both to the API. The API runs `analyzeMarket` and `coordinateSiloV19` including the eight specialist agents, then persists the research result. Forex worker support remains disabled until a broker feed and session calendar are configured.

**Not live yet:** Railway API/PostgreSQL and Kronos inference are not deployed; Kaggle secrets are not configured and the notebook has not been run. A normalized reference equity of 1 is used only for research risk-gate geometry, not account sizing. No broker orders are supported.

No Railway deployment, PostgreSQL provisioning, public domain or paid usage was started. Deployment requires explicit approval. See `docs/silo-api-kaggle-queue-v1.0.md`.
