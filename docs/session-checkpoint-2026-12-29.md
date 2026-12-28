# Al ver — Session checkpoint (2026-12-29)

## Active architecture
- GitHub: source control, version history, CI, and artifacts.
- Kaggle: primary on-demand compute and research runtime.
- Google Colab: secondary on-demand runtime for the same code.
- Railway remains paused and must not be provisioned or charged without explicit approval.
- Codespaces is not part of the active runtime architecture.

## Implemented and merged
- Local research runner: `scripts/silo_local_runner.ts`.
- Local Kronos + SILO pipeline: `services/local_runner/run_research.py`.
- Kaggle notebook: `notebooks/kaggle_silo_worker.ipynb`.
- Colab notebook: `notebooks/colab_silo_research.ipynb`.
- Local runner smoke test and CI validation for TypeScript, Python compilation, and notebook JSON.
- Existing hosted PostgreSQL/API queue is retained as legacy code; the new local runner path does not depend on it.
- Research-only safeguards remain enabled: no broker orders or live trade execution.

## Git state
- PR #6 was merged into `main`.
- Merge commit: `37f64adf011300f444b10afd3cf640505e6f1e5b`.
- Previous CI checks on the implementation branch passed.

## Not yet verified
- No real execution has yet been performed in Kaggle or Colab.
- Kronos model inference has not yet been validated in either hosted notebook runtime.
- Therefore live/automatic TradingView processing is not active or confirmed.

## Next step
Run one notebook manually in Kaggle or Colab, inspect the generated Kronos forecast and SILO research artifacts, then fix any runtime-specific errors and record the successful run. Do not enable paid infrastructure or live order execution without explicit approval.
