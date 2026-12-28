## Four-part operating architecture — Kaggle + Railway + Colab + Codespaces

The current target architecture uses four distinct environments:

- **Kaggle:** primary AI/research compute center for Kronos inference and GPU-heavy analysis when sessions are available; it is not a guaranteed 24/7 host.
- **Railway:** intended always-on host for the SILO control plane, APIs, TradingView receiver, durable PostgreSQL queue and persistent service endpoints.
- **Google Colab:** secondary compute and fallback when Kaggle is unavailable.
- **GitHub Codespaces:** development, debugging and tests.

GitHub remains the shared source of truth and audit history, not a fifth runtime. Core SILO must continue operating if Kaggle or Colab disconnects.

### SILO API + worker queue

The initial SILO API and PostgreSQL-backed job queue are implemented under `services/silo_api/`. TradingView receiver-to-SILO intake, idempotent enqueue, lease-based Kaggle/Colab job claims, completion and result lookup are provided. The Kaggle polling notebook, Kronos inference adapter and integration of worker results into `coordinateSiloV19` remain pending. The system is not yet a live end-to-end feed.

No Railway deployment, PostgreSQL provisioning, public domain or paid usage was started. Deployment requires explicit approval. See `docs/silo-api-kaggle-queue-v1.0.md` and `docs/research-runtimes-kaggle-colab-codespaces-v1.0.md`.
