undefined

## 1.17 — Four-part Kaggle + Railway + Colab + Codespaces architecture
- Defined Kaggle as the primary AI/research compute center, Railway as the intended always-on SILO/API control plane, Colab as secondary/fallback compute, and Codespaces as development/test.
- Clarified that Kaggle and Colab sessions are temporary and cannot be claimed as guaranteed permanent 24/7 hosts; core SILO remains on Railway and must continue if research workers disconnect.
- Specified the durable job-queue, worker handoff, provenance, idempotency and fallback workflow.
- GitHub remains the shared source of truth and audit trail, not a fifth runtime.
- Documentation only: no Railway deployment, new service, paid usage, Kaggle/Colab session or live integration was started. SILO ingestion API and end-to-end job execution remain pending.
