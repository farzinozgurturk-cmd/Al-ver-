undefined

## Four-part operating architecture — Kaggle + Railway + Colab + Codespaces

The current target architecture uses four distinct environments:

- **Kaggle:** primary AI/research compute center for Kronos inference and GPU-heavy analysis when sessions are available; it is not a guaranteed 24/7 host.
- **Railway:** intended always-on host for the SILO control plane, APIs, TradingView receiver, job queue and persistent service endpoints.
- **Google Colab:** secondary compute and fallback when Kaggle is unavailable.
- **GitHub Codespaces:** development, debugging and tests.

GitHub remains the shared source of truth and audit history, not a fifth runtime. Core SILO must continue operating if Kaggle or Colab disconnects. Railway deployment, the SILO ingestion API, durable queue/storage and end-to-end worker handoff are still pending. No deployment or paid usage was started by documenting this architecture. See `docs/research-runtimes-kaggle-colab-codespaces-v1.0.md`.
