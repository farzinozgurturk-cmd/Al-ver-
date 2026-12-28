# Al ver — Kaggle / Colab / Codespaces research runtime plan

Status: notebook scaffold committed; remote execution has not yet been run or verified.

## Runtime responsibilities

- GitHub: source of truth, code review, version history and reviewed test reports.
- Kaggle: primary ephemeral research worker for Kronos smoke tests and small chronological walk-forward evaluations.
- Google Colab: optional secondary ephemeral notebook environment for experiments; not a persistent service.
- GitHub Codespaces: development and debugging only; monthly free core-hour quota is limited and is not an always-on host.
- The previous GratisVPS proposal is retired and is not part of the current architecture.

## Kaggle notebook

Path: `notebooks/kaggle_kronos_smoke_test.ipynb`

The notebook:
1. Clones the Al ver repository and upstream Kronos at the pinned source commit.
2. Installs the small runtime dependencies while retaining Kaggle's preinstalled PyTorch.
3. Checks CPU/GPU availability.
4. Fetches public Binance BTC/USDT spot 5-minute OHLCV data (no exchange key).
5. Validates candle ordering and OHLC bounds.
6. Loads the existing Al ver Kronos wrapper and produces a three-candle research forecast.
7. Runs a small chronological walk-forward forecast-error evaluation.
8. Writes JSON reports to Kaggle output storage.

## Execution and safety

- Enable Internet in Kaggle Notebook settings. Select GPU if available; CPU fallback is supported but may be slow.
- Kaggle account authentication and notebook execution must be completed by the account owner in Kaggle. This repository commit does not launch a Kaggle session.
- The Hugging Face model revision is not pinned in the current service configuration. The notebook records this status; do not treat results as production validation until an immutable model revision is selected and tested.
- Kaggle/Colab sessions are temporary. Download reviewed reports and commit only sanitized outputs to GitHub.
- Never put API keys, access tokens, wallet secrets or broker credentials in the notebook or repository.
- Forecasts are research-only. No order placement, broker connection or automatic strategy change is allowed.
- Failure or disconnection of Kaggle/Colab must not stop the core SILO design; these are optional research workers, not the live control plane.

## Acceptance checks

A run is considered a successful smoke test only if:
- Dependencies import and the upstream source commit matches the pinned SHA.
- Public OHLCV retrieval succeeds and the input passes validation.
- Kronos returns exactly three finite forecast candles.
- Walk-forward evaluation completes without passing future candles into the prediction input.
- Runtime, device, model revision status and forecast metrics are saved in the JSON report.

A successful smoke test is not a profitability claim and does not establish production readiness.
