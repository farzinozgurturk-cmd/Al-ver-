# Al ver dual-runtime architecture: GratisVPS + Kaggle

Status: architecture and integration contract recorded. This change does not claim that either provider is connected or deployed.

## Objective

Keep the always-on trading-analysis control plane independent from Kaggle notebook availability. Kaggle is an on-demand/batch compute worker only; it is never a runtime dependency for core SILO decisions, risk checks, API availability, or trade safety.

## Responsibilities

### GratisVPS — always-on lightweight control plane (initial test host)
- Run the Al ver API gateway, job queue/outbox, health checks, and lightweight SILO coordination.
- Receive/normalize market data and preserve timestamps, venue, symbol, timeframe, and candle-close status.
- Store job metadata, model provenance, results, errors, and audit events.
- Continue baseline analysis when Kaggle is offline.
- Do not assume the advertised 2 vCPU / 2 GB RAM can run Kronos inference. Keep Kronos inference disabled on this host until a measured memory/latency test passes.
- Confirm shared-IP/NAT ingress, HTTPS, firewall and provider port mapping before exposing any endpoint.

### Kaggle — ephemeral compute worker
- Run scheduled or manually triggered batch work: Kronos inference experiments, training, walk-forward evaluation, and historical backtests.
- Pull only explicitly queued, non-sensitive jobs from the GratisVPS HTTPS API; upload result artifacts and compact result metadata.
- Never hold broker credentials, exchange secrets, wallet keys, or production trading credentials.
- Never be treated as a continuously available endpoint. Notebook sessions can stop, quotas can change, and jobs may be delayed or retried.
- Export required outputs before a session ends. A lost session must not lose the source job or block SILO.

### GitHub — source of truth
- Keep code, schemas, deployment instructions, and CI history versioned.
- Store no provider passwords, API keys, Kaggle tokens, SSH private keys, or broker credentials.
- CI validates source and contracts; it does not prove a live provider deployment.

## Asynchronous hand-off contract

Use an outbound-pull pattern because a Kaggle notebook is not a stable inbound server:

1. GratisVPS creates a job with a unique idempotency key and status `queued`.
2. Kaggle worker authenticates outbound to GratisVPS and requests the next compatible job.
3. GratisVPS leases the job with an expiry and attempt count. A worker heartbeat extends the lease while active.
4. Kaggle executes the task and posts a result referencing the same job id, input hash, model name, immutable model revision, code revision, and creation time.
5. GratisVPS validates schema, provenance, freshness and duplicate status, then marks the job `completed` or `rejected`.
6. Expired leases return to the queue with bounded retries. Duplicate submissions are idempotent.
7. SILO consumes only validated, fresh results. Missing, stale, malformed or unavailable Kaggle output is treated as `NO_EXTERNAL_OPINION`, not as a reason to stop baseline analysis.

Suggested API resources (implementation remains a separate task):
- `POST /internal/compute/jobs` — create a job (GratisVPS internal producer).
- `POST /worker/v1/claim` — Kaggle claims one job.
- `POST /worker/v1/heartbeat` — renew a lease.
- `POST /worker/v1/results` — submit result and provenance.
- `GET /internal/compute/jobs/{id}` — inspect state.

All endpoints require HTTPS and scoped bearer credentials. Worker tokens must be rotatable and restricted to claim/heartbeat/result operations. Add request size limits, rate limits, timestamp validation, replay protection and audit logs. Do not put secrets in job payloads.

## Job classes and fallback

| Work | Preferred runtime | If Kaggle is unavailable |
|---|---|---|
| Core SILO consensus and risk veto | GratisVPS | Continue locally |
| Market-data intake and health checks | GratisVPS | Retry/reconnect; block new trade decisions on stale data |
| Kronos research forecast | Kaggle batch worker | Mark unavailable; continue without Kronos |
| Training and walk-forward evaluation | Kaggle | Queue until next worker run |
| Historical backtests | Kaggle | Queue or run smaller CPU batch separately |
| Audit and job metadata | GratisVPS + GitHub backup | Preserve local queue; export backups |

## Trading safety and reliability

- Fail closed: if market data, timestamps, risk state, or broker state are stale/unknown, do not open new trades.
- Kaggle output is research-only and cannot directly place, modify, or close orders.
- Every model result must include input hash, model/revision, code commit, timeframe, symbol, venue, generated-at timestamp, and warnings.
- Enforce TTL per symbol/timeframe; never reuse an old forecast as current.
- Use bounded retries, dead-letter status, idempotency keys and a single authoritative job state.
- Back up the database and job ledger off-host. GratisVPS is advertised as a one-year service whose data is deleted at expiry; it cannot be the only copy.
- Monitor GratisVPS API health, disk, RAM, CPU, queue age, worker last-seen time, failed jobs and backup age.
- A two-provider setup does not guarantee zero downtime. True failover also requires a separately hosted standby control plane, replicated state, tested restore, DNS/ingress strategy and operational checks.

## Deployment sequence

1. Confirm GratisVPS account/server exists, exact plan is $0, Ubuntu version, SSH route, public ingress/NAT mapping and resource limits. No paid add-ons.
2. Deploy only the lightweight API/health/job-control service first; keep the service private until HTTPS and auth are verified.
3. Measure RAM/CPU and restart behavior under load. Do not deploy Kronos inference to the 2 GB host unless it passes a repeatable test.
4. Create a Kaggle notebook worker that reads the versioned job schema, authenticates with Kaggle Secrets, claims jobs, executes a bounded batch, and posts results.
5. Test worker interruption, expired lease, duplicate result, malformed output, stale result and no-worker fallback.
6. Only then enable SILO consumption of validated Kronos research output. Keep all broker order execution disabled until separately validated and approved.

## Required secrets (never commit)

GratisVPS host secret store:
- `ALVER_WORKER_TOKEN_HASH` or equivalent securely stored worker-token verifier.
- Database credentials and API signing material, if applicable.

Kaggle Secrets:
- `ALVER_WORKER_TOKEN`
- `ALVER_CONTROL_PLANE_URL`

Do not put the token itself in notebook source, outputs, logs, or GitHub. Rotate it after any suspected exposure.

## Acceptance checks

- GratisVPS core health endpoint remains available while Kaggle is stopped.
- SILO produces baseline analysis without a Kaggle result.
- One Kaggle job is claimed once; repeated result submission is idempotent.
- Expired jobs are retried within a configured limit and then dead-lettered.
- Stale or wrong-symbol/wrong-timeframe results are rejected.
- Kaggle cannot access broker credentials or submit orders.
- Restarting GratisVPS recovers queued job metadata from persistent storage.
- Backups restore successfully to a separate location.
- Actual performance, availability and failover are measured; no zero-downtime claim is made before those tests pass.

## Current implementation boundary

The existing Kronos FastAPI service contract remains research-only. The existing SILO coordinator remains the baseline decision layer. This architecture document does not yet add the queue endpoints, Kaggle notebook, VPS deployment, database replication, or live market/broker connections. Those require separate code changes and provider credentials. No paid resource is authorized.
