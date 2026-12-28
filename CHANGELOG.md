## 1.18 — SILO API and durable Kaggle queue

- Added Node.js 22 SILO API under `services/silo_api/` with PostgreSQL-backed durable job storage.
- Added authenticated TradingView alert intake, freshness/direction/price validation, idempotent enqueue and research-only tagging.
- Added lease-based worker claim for Kaggle/Colab, worker-owned completion, job status/result lookup and database health check.
- Added schema, Dockerfile, service documentation and GitHub Actions checks.
- Added architecture and deployment-gate documentation. Kaggle polling notebook, Kronos adapter and direct integration into `coordinateSiloV19` remain pending.
- No Railway deployment, database provisioning, domain, secret or paid resource was created. Deployment awaits explicit user approval.

## 1.17 — Four-part Kaggle + Railway + Colab + Codespaces architecture
- Defined Kaggle as the primary AI/research compute center, Railway as the intended always-on SILO/API control plane, Colab as secondary/fallback compute, and Codespaces as development/test.
- Clarified that Kaggle and Colab sessions are temporary and cannot be claimed as guaranteed permanent 24/7 hosts; core SILO remains on Railway and must continue if research workers disconnect.
- Specified the durable job-queue, worker handoff, provenance, idempotency and fallback workflow.
- GitHub remains the shared source of truth and audit trail, not a fifth runtime.
- Documentation only: no Railway deployment, new service, paid usage, Kaggle/Colab session or live integration was started. SILO ingestion API and end-to-end job execution remain pending.
