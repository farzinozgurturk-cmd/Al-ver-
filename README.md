## Three-part operating architecture — GitHub + Kaggle + Google Colab

- **GitHub:** source of truth, version control, CI checks, change history and research artifacts.
- **Kaggle:** primary on-demand compute for crypto market research and Kronos experiments.
- **Google Colab:** secondary/fallback compute using the same research code and input/output contract.

**Railway is paused and is not part of the active architecture.** No Railway service, database, domain, deployment, paid plan or credit usage is authorized. Codespaces is not part of this three-part runtime.

## Current SILO pipeline status

The SILO coordinator and specialist agents are in the repository. The existing queue API and Kaggle worker source are also present, but the queue API currently expects a PostgreSQL-backed service and the worker expects a reachable `SILO_API_URL`; Kronos inference also expects a reachable `KRONOS_ENDPOINT`.

**Important blocker:** neither Kaggle nor Colab provides a dependable always-on public webhook/API endpoint. With Railway paused, the current TradingView → receiver → PostgreSQL queue → worker pipeline cannot run end-to-end. The existing worker notebooks must not be started until a compatible queue/API and Kronos inference endpoint are provided or replaced with an on-demand local research mode.

Next implementation step: adapt the pipeline to a self-contained, on-demand Kaggle/Colab research run with durable GitHub artifacts, then validate identical runs in both environments. TradingView live intake and 24/7 processing remain disabled until a separately approved always-on host is selected.

Forex remains disabled until a broker feed and session calendar are integrated. Current analysis is research-only: no broker orders, no actual account sizing, and normalized reference equity 1 is only for risk-gate geometry.
