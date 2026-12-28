# Al ver — Kaggle + Google Colab + Codespaces research runtime plan

Status: Kaggle notebook scaffold committed; neither Kaggle nor Colab execution has yet been run or verified.

## Unified architecture

Kaggle and Google Colab are complementary, temporary compute workers under one shared GitHub-controlled workflow. They are not separate sources of truth.

- GitHub: single source of truth for code, notebook versions, pinned inputs, reviewed reports and change history.
- Kaggle: primary ephemeral worker for Kronos smoke tests and small chronological walk-forward evaluations.
- Google Colab: secondary/fallback ephemeral worker for the same research workload, reruns and comparison checks.
- GitHub Codespaces: development and debugging only; limited free core-hour quota, not an always-on host.
- GratisVPS is retired and is not part of this architecture.

## Shared workflow

1. Keep canonical code, configuration and the upstream Kronos source commit in GitHub.
2. Run research in Kaggle or Colab from the same GitHub commit and input-data specification.
3. Record runtime name, commit SHA, dataset symbol/timeframe/range, model revision, device, timestamp and evaluation metrics.
4. Save outputs separately under research-runs/kaggle/ and research-runs/colab/ so workers cannot overwrite each other's reports.
5. Compare results only when code, model revision and data windows are equivalent; document differences.
6. Review and sanitize results before committing them to GitHub. Never let a notebook modify production strategy settings.

## Kaggle

- Primary environment for Kronos research smoke tests and small walk-forward evaluations.
- Current notebook: notebooks/kaggle_kronos_smoke_test.ipynb.
- Enable Internet; select GPU if available. CPU fallback may be slow.
- Account authentication and execution must be completed by the account owner. A GitHub commit does not launch a Kaggle session.

## Google Colab

- Secondary environment for rerunning the same Kronos research workflow when Kaggle is unavailable or for independent comparison.
- Open the existing GitHub notebook in Colab using File → Open notebook → GitHub, then select the Al ver repository and notebook.
- Select an available runtime accelerator when offered; availability and quotas are controlled by Google and are not guaranteed.
- Colab sessions are temporary. Save reports from the session and review them before committing to GitHub.
- Use the same repository commit, model revision and data window as Kaggle for meaningful comparison.
- The current notebook is a starting point, not yet verified as Colab-compatible. Package installation, filesystem paths and accelerator detection must pass a real Colab run before compatibility is claimed.

## Current Kaggle notebook

The notebook clones Al ver and upstream Kronos at a pinned source commit, checks CPU/GPU availability, fetches public Binance BTC/USDT spot 5-minute OHLCV data without an exchange key, validates candles, produces a three-candle research forecast, runs a small chronological walk-forward forecast-error evaluation and writes JSON reports.

## Shared report contract

Each report should identify runtime (kaggle or colab), Git commit SHA, upstream Kronos source SHA, model identifier and immutable model revision (or explicit unpinned status), market/symbol/timeframe/data window/candle count, CPU/GPU details, forecast and walk-forward metrics, run timestamp, status and error summary.

## Execution and safety

- The Hugging Face model revision is not pinned in the current service configuration. Do not treat results as production validation until an immutable model revision is selected and tested.
- Kaggle and Colab sessions are temporary and may disconnect. Neither is a persistent service or live trading control plane.
- Never put API keys, access tokens, wallet secrets or broker credentials in notebooks or the repository.
- Forecasts are research-only. No order placement, broker connection or automatic strategy change is allowed.
- Failure of either worker must not stop SILO. The other can be used for research reruns, but does not automatically inherit the failed worker's session or files.

## Acceptance checks

A run succeeds only if dependencies import, upstream source SHA matches, public OHLCV retrieval and validation pass, Kronos returns exactly three finite forecast candles, walk-forward evaluation avoids future-data leakage, and runtime/device/model revision/metrics are saved.

A cross-runtime comparison is valid only when code commit, model revision and data window are aligned. A successful smoke test is not a profitability claim and does not establish production readiness.
