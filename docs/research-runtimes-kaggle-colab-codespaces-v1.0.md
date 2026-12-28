# Al ver — Four-part operating architecture: Kaggle + Railway + Colab + Codespaces

Status: architecture defined and documented only. No new deployment, service, billing, Kaggle session or live integration was started by this change.

## Four-part architecture

The four environments have distinct roles and share state through versioned GitHub code and approved artifacts.

1. **Kaggle — primary AI/research compute center**
   - Runs Kronos inference, GPU-heavy analysis and chronological walk-forward research when a Kaggle session is available.
   - Acts as Al ver's primary model-compute environment, not as the always-on production host.
   - Kaggle sessions are temporary and can stop or disconnect; permanent 24/7 execution is not guaranteed.

2. **Railway — permanent online control plane and service host**
   - Intended always-on host for SILO API/coordinator, TradingView webhook receiver, job queue/scheduler and persistent service endpoints.
   - Receives validated market observations and TradingView alerts, stores/queues jobs, dispatches research jobs to Kaggle when available, and accepts signed/validated results.
   - Runs core SILO monitoring and fallback analysis even while Kaggle is offline.
   - Production readiness requires deployed source, HTTPS, secrets, durable storage/idempotency, health checks and end-to-end tests.
   - Railway deployment and any resource usage remain subject to the user's explicit approval. Do not enable paid usage or upgrades without approval.

3. **Google Colab — secondary compute and Kaggle fallback**
   - Runs the same approved Kronos workload when Kaggle is unavailable or for independent comparison.
   - Uses the same commit, model revision and data window for comparable runs.
   - It is temporary compute, not a permanent host.

4. **GitHub Codespaces — development and verification**
   - Used for code editing, debugging, unit/type checks and small reproductions.
   - Not the live service host and not the main GPU inference environment.
   - Stop idle Codespaces; do not enable paid usage without explicit approval.

## GitHub — shared source of truth

GitHub is the version-control and audit layer used by all four environments; it is not counted as a fifth compute/runtime environment. It stores source code, notebooks, configuration templates, workflow definitions, reviewed reports and commit history. Secrets must stay in approved secret managers, never in the repository or notebooks.

## End-to-end workflow

1. Railway keeps the online SILO/API control plane available and accepts authenticated service-to-service traffic.
2. SILO evaluates incoming market data using its available local/core analysis path; Kaggle is not a dependency for basic operation.
3. Railway queues a research job with a unique ID, input-data reference, code commit and immutable model revision.
4. Kaggle claims/runs the job when a session is available and returns a result with job ID, provenance, timestamps and metrics.
5. Railway validates freshness, schema, job identity and idempotency before storing the result and passing it to SILO as a secondary research opinion.
6. If Kaggle is unavailable or times out, Railway may route the same approved job to Colab when configured; otherwise SILO continues without the Kronos result.
7. Codespaces changes enter through Git review, tests and commits; runtime workers consume only approved revisions.
8. TradingView alerts are accepted only after the deployed receiver forwards them successfully to the SILO ingestion API. No order execution is implied.

## Reliability and safety rules

- **No false 24/7 claim for Kaggle or Colab.** Only the deployed Railway control plane is intended to stay online.
- A Kaggle/Colab outage must not stop core SILO monitoring, risk checks or alert intake.
- Queue jobs must be idempotent and persisted outside an ephemeral notebook session. Use durable storage/queue semantics; in-memory notebook state is not sufficient.
- Every result must include job ID, code commit, model identifier and immutable model revision, data window, runtime, device, start/end timestamps and metrics.
- Reject stale, duplicate, malformed or mismatched results. Never allow research outputs to bypass SILO risk vetoes.
- All model outputs and TradingView alerts remain research-only. No automatic live order execution or automatic strategy promotion.
- Never store API keys, broker credentials, wallet secrets or access tokens in GitHub or notebooks.
- Before production use, complete a Railway deploy only after explicit user approval, add the SILO HTTP ingestion route, configure secrets, provision only approved storage, and pass an end-to-end health/alert/job/result test.

## Current implementation versus target

| Component | Current state | Target role |
| --- | --- | --- |
| Kaggle | Notebook scaffold committed; actual run unverified | Primary temporary Kronos compute |
| Railway | Trial project/resource inspected; no source deployment or running service | Always-on SILO/API control plane |
| Google Colab | Workflow documented; compatibility/run unverified | Secondary temporary compute |
| GitHub Codespaces | Usage documented; no Codespace created | Development and test environment |
| GitHub | Source and history available | Shared source of truth and audit trail |
| SILO ingestion API | Not yet implemented/deployed | Durable alert/job/result intake |

## Acceptance checks

- Railway health endpoint remains available independently of Kaggle and Colab sessions.
- SILO core analysis and risk veto work when both research workers are offline.
- A Railway job can be claimed and completed by Kaggle, with a durable result accepted exactly once.
- Colab can run the same pinned job contract as fallback.
- Duplicate, stale, malformed and wrong-commit results are rejected.
- TradingView alert reaches the deployed SILO ingestion route and receives acknowledgement only after successful validation/forwarding.
- No live order path is enabled by these integrations.
- Resource use and billing are visible; no paid plan or upgrade is activated without explicit approval.
