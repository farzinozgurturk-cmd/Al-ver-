# Al ver — local Kronos + SILO research runner

The active compute direction is GitHub + Al ver HyperCompute. HyperCompute is the local-first execution controller built on HyperCore; it detects available CPU/GPU resources and runs bounded work without renting or provisioning cloud infrastructure. Kaggle and Google Colab notebooks remain compatibility/fallback paths until local HyperCompute runs are validated on the target machine. Railway is paused. The local runner does not require PostgreSQL, a hosted SILO API, or a hosted Kronos endpoint.

## Run locally through HyperCompute\n\nFrom the repository root, install the dependencies in `services/local_runner/requirements.txt`, install Node.js/npm, then run:\n\n```sh\nALVER_SYMBOL=BTCUSDT ALVER_MARKET_TYPE=spot ALVER_INTERVAL=1h python services/local_runner/run_research.py\n```\n\nThe runner uses HyperCompute to fetch the 5m, 1h and 4h candle sets concurrently with bounded local workers. Kronos uses CUDA/ROCm through PyTorch when a compatible accelerator is detected; otherwise it runs on CPU. The run manifest records HyperCompute resource and accelerator status. This is local execution on the machine where the command runs, not remote GPU hosting.\n\n## Compatibility run in Kaggle or Colab
1. Open `notebooks/kaggle_silo_worker.ipynb` or `notebooks/colab_silo_research.ipynb`.
2. Set `ALVER_SYMBOL` (for example `BTCUSDT`), `ALVER_MARKET_TYPE` (`spot` or `perpetual`) and `ALVER_INTERVAL` (`5m`, `1h`, or `4h`).
3. Run all cells. The notebook installs the local runner dependencies, checks out Kronos source at commit `67b630e67f6a18c9e9be918d9b4337c960db1e9a`, and starts `services/local_runner/run_research.py`.
4. The runner downloads 400 completed candles for 5m/1h/4h from Binance, loads Kronos-small and its tokenizer locally, runs a three-candle forecast, and invokes the repository's existing TypeScript `analyzeMarket` + `coordinateSiloV19` functions. All ten specialist agents run, including the read-only Bitcoin On-Chain Intelligence and Binance CVD agents.
5. JSON audit output and forecast CSV are saved under `alver_output` in the notebook runtime.

The runner also collects a free rolling CVD snapshot from Binance public aggregate trades (up to 1,000 latest aggregate trades; no API key or paid data plan) and passes it to the CVD specialist. The collector classifies aggressive buyer/seller quote volume using Binance maker-side flags. This is a Binance-only rolling window, not full-market or lifetime CVD. TradingView is for chart-side comparison/visual review; this pipeline does not claim to fetch raw trades from TradingView.

The runner also collects read-only Bitcoin network context from the public mempool.space API: mempool transaction count/virtual size, recommended fee rates, current tip height, and recent block activity. The On-Chain agent reports congestion context but always abstains from LONG/SHORT because network congestion alone does not establish price direction. Neither source identifies exchange inflows/outflows or wallet ownership.

To use your own Bitcoin Core node, set `BITCOIN_RPC_URL`, `BITCOIN_RPC_USER`, and `BITCOIN_RPC_PASSWORD` as Kaggle Secrets or Colab Secrets/environment variables. The runner prefers this source when all three are present and falls back to mempool.space otherwise. The RPC endpoint must be reachable from the notebook session; do not expose RPC publicly without a firewall/VPN and dedicated RPC credentials. Never put credentials in the notebook or GitHub. The integration calls only fixed read-only methods and has no wallet or transaction-broadcast capability. Bitcoin Core RPC access is optional and requires a node already running outside the notebook; Kaggle/Colab do not host or launch a full node. Bitcoin Core RPC credentials generally have broad node privileges, so protect them as administrator secrets even though this client only calls a fixed allow-list of read-only methods.

The exact Hugging Face model and tokenizer commit SHAs are resolved at runtime and recorded in each result's provenance. This makes each result reproducible from its recorded revisions even if upstream model branches later move.

## Supported scope and limits
- Crypto spot and USD-M perpetual candles from public Binance endpoints.
- Bitcoin network activity context from Bitcoin Core read-only JSON-RPC (`getblockchaininfo`, `getmempoolinfo`, `estimatesmartfee`, `getblockhash`, `getblockstats`) when configured; otherwise mempool.space public read-only endpoints.
- Forex is deliberately blocked until a broker OHLCV feed and session-aware calendar are implemented.
- Each notebook is manually started and runs only while its session is alive. This is not a 24/7 service, scheduler, public API, or TradingView webhook receiver.
- The result is research-only. The runner sets reference equity to 1 only for risk-gate geometry; it does not calculate the user's actual account size and cannot place orders. Toobit is the sole exchange integration target; read-only account/position checks are available through `toobit_futures.py`. KuCoin is disabled.
- The old PostgreSQL queue API and hosted worker remain in the repository for compatibility, but are not used by this local runner.

## Local smoke test
`npx --yes tsx scripts/silo_local_runner.test.mjs`

No paid hosting or Railway resources are required.


### CVD interpretation
- `deltaQuote = takerBuyQuote - takerSellQuote`; positive means aggressive buying exceeded aggressive selling in the sampled window.
- The CVD specialist marks BUY_PRESSURE/SELL_PRESSURE only when the rolling delta percentage reaches ±5%; otherwise it remains BALANCED.
- CVD is supporting evidence only. It cannot independently force a LONG/SHORT decision or bypass the risk veto.
- Binance public endpoints are rate-limited and availability may vary. The sampled 1,000 aggregate trades are a short rolling snapshot; use the same symbol and spot/perpetual market when comparing with TradingView.


## Binance Order Flow, evidence judge and adaptive fusion

The local runner also collects a best-effort Binance snapshot: rolling CVD over up to 1,000 aggregate trades, 100-level order-book imbalance, and (for perpetual markets) funding, open interest and recent force-order records. Order Flow only casts a directional vote when CVD and order-book imbalance agree beyond documented thresholds. Partial/unavailable data is reported; it does not stop the rest of the research run. This is Binance-only data, not a consolidated market feed.

The JEV-style evidence judge is a deterministic evidence-quality and freshness evaluator, not a generative model or price oracle. Adaptive specialist weights remain at baseline until at least 30 resolved labeled outcomes are provided per specialist. Neither component independently creates an order; a strong conflict can only veto an otherwise eligible research entry.
