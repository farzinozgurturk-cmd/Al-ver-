# Al ver — local Kronos + SILO research runner

The active runtime architecture is GitHub + Kaggle + Google Colab. Railway is paused. The local runner is the primary on-demand execution path and does not require PostgreSQL, a hosted SILO API, or a hosted Kronos endpoint.

## Run in Kaggle or Colab
1. Open `notebooks/kaggle_silo_worker.ipynb` or `notebooks/colab_silo_research.ipynb`.
2. Set `ALVER_SYMBOL` (for example `BTCUSDT`), `ALVER_MARKET_TYPE` (`spot` or `perpetual`) and `ALVER_INTERVAL` (`5m`, `1h`, or `4h`).
3. Run all cells. The notebook installs the local runner dependencies, checks out Kronos source at commit `67b630e67f6a18c9e9be918d9b4337c960db1e9a`, and starts `services/local_runner/run_research.py`.
4. The runner downloads 400 completed candles for 5m/1h/4h from Binance, loads Kronos-small and its tokenizer locally, runs a three-candle forecast, and invokes the repository's existing TypeScript `analyzeMarket` + `coordinateSiloV19` functions. All ten specialist agents run, including Bitcoin On-Chain Intelligence and Binance Order Flow.
5. JSON audit output and forecast CSV are saved under `alver_output` in the notebook runtime.

The runner also collects read-only Bitcoin network context from the public mempool.space API: mempool transaction count/virtual size, recommended fee rates, current tip height, and recent block activity. The On-Chain agent reports congestion context but always abstains from LONG/SHORT because network congestion alone does not establish price direction. Neither source identifies exchange inflows/outflows or wallet ownership.\n\nTo use your own Bitcoin Core node, set `BITCOIN_RPC_URL`, `BITCOIN_RPC_USER`, and `BITCOIN_RPC_PASSWORD` as Kaggle Secrets or Colab Secrets/environment variables. The runner prefers this source when all three are present and falls back to mempool.space otherwise. The RPC endpoint must be reachable from the notebook session; do not expose RPC publicly without a firewall/VPN and dedicated RPC credentials. Never put credentials in the notebook or GitHub. The integration calls only fixed read-only methods and has no wallet or transaction-broadcast capability. Bitcoin Core RPC access is optional and requires a node already running outside the notebook; Kaggle/Colab do not host or launch a full node. Bitcoin Core RPC credentials generally have broad node privileges, so protect them as administrator secrets even though this client only calls a fixed allow-list of read-only methods.

The runner additionally collects Binance aggregate trades for a rolling 1,000-trade CVD snapshot and a 100-level order-book imbalance. USD-M perpetual runs also attempt funding, open-interest and recent force-order snapshots; venue/API limitations are reported rather than fabricated. CVD and book imbalance must agree before the Order Flow specialist casts a directional vote.\n\nThe JEV-style evidence judge is a deterministic, auditable evidence-quality evaluator, not a generative AI model. It scores freshness, evidence coverage and directional agreement. The adaptive fusion engine starts from fixed documented weights and only calibrates a specialist after at least 30 resolved, labeled forecast outcomes. `recordSpecialistOutcome` provides the outcome-update function; until a caller supplies persisted outcome history, weights remain at their base values. Neither module can independently create a trade; strong disagreement can only veto an otherwise eligible SILO entry.\n\nThe exact Hugging Face model and tokenizer commit SHAs are resolved at runtime and recorded in each result's provenance. This makes each result reproducible from its recorded revisions even if upstream model branches later move.

## Supported scope and limits
- Crypto spot and USD-M perpetual candles from public Binance endpoints.
- Bitcoin network activity context from Bitcoin Core read-only JSON-RPC (`getblockchaininfo`, `getmempoolinfo`, `estimatesmartfee`, `getblockhash`, `getblockstats`) when configured; otherwise mempool.space public read-only endpoints.
- Forex is deliberately blocked until a broker OHLCV feed and session-aware calendar are implemented.
- Each notebook is manually started and runs only while its session is alive. This is not a 24/7 service, scheduler, public API, or TradingView webhook receiver.
- The result is research-only. The runner sets reference equity to 1 only for risk-gate geometry; it does not calculate the user's actual account size and cannot place orders.
- The old PostgreSQL queue API and hosted worker remain in the repository for compatibility, but are not used by this local runner.

## Local smoke test
`npx --yes tsx scripts/silo_local_runner.test.mjs`

No paid hosting or Railway resources are required.
