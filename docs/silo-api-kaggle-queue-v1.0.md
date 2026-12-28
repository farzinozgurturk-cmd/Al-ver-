# Al ver — three-runtime research architecture v1.2

## Active runtime roles
1. **GitHub** stores source code, version history, CI results and validated research artifacts.
2. **Kaggle** is the primary on-demand compute environment for market-data experiments and Kronos research.
3. **Google Colab** is the secondary/fallback environment and must use the same code revision, model revision and data window as Kaggle for comparisons.

Railway is paused and excluded. Do not provision services, databases, domains or paid resources there unless the user explicitly reauthorizes it.

## Current implementation boundary
The SILO coordinator, eight specialist agents, API source, worker source and Kaggle notebook exist in the repository. However, the current worker requires a reachable `SILO_API_URL` and `KRONOS_ENDPOINT`; the API requires PostgreSQL. Those endpoints and database are not deployed.

Kaggle and Colab are on-demand notebook runtimes, not reliable always-on public servers. They cannot, by themselves, receive TradingView webhooks continuously. Therefore the current TradingView → receiver → PostgreSQL queue → Kaggle worker flow is **not operational** while Railway is paused.

## Required adaptation before execution
- Replace the hosted PostgreSQL queue dependency with an on-demand local research input/output path.
- Run the SILO evaluation locally in the notebook/runtime, and export immutable run artifacts to GitHub.
- Provide a local or notebook-hosted Kronos inference path, or explicitly configure a separately hosted inference endpoint.
- Add a Colab notebook matching the Kaggle research workflow.
- Validate one identical market-data window and immutable model revision in both environments before comparing results.

## Security / safety
TradingView-facing authentication remains disabled per user request. Internal service-to-service bearer authentication remains mandatory if the hosted API path is restored. Never put API keys or tokens in GitHub; use Kaggle Secrets and Colab Secrets. No order execution is supported.

## Research limitations
Crypto candles currently come from public Binance spot or USD-M perpetual endpoints. Forex is disabled until a broker feed and session calendar are integrated. The normalized reference equity of 1 is research-only risk-gate geometry, not account sizing. No live signal, 24/7 processing or end-to-end run is claimed.
