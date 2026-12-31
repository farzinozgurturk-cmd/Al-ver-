# Al ver — HyperCompute local research runner

**Active engine: Al ver HyperCompute. Kaggle is temporarily disabled.** The archived Kaggle notebook must not be started or used. Google Colab is also inactive during this migration. Railway and paid cloud compute remain disabled.

## Run

From the repository root, install `services/local_runner/requirements.txt`, install Node.js/npm, then run:

```sh
ALVER_COMPUTE_BACKEND=hypercompute ALVER_SYMBOL=BTCUSDT ALVER_MARKET_TYPE=spot ALVER_INTERVAL=1h python services/local_runner/run_research.py
```

HyperCompute runs bounded local tasks through HyperCore. The runner fetches completed Binance candles for 5m, 1h and 4h concurrently, then runs the existing SILO coordinator and specialist agents. Kronos is optional and uses PyTorch CUDA/ROCm when a compatible GPU is detected; otherwise it falls back to CPU. The output provenance records the engine, device and accelerator status.

## GPU setup and verification

1. Install a PyTorch build compatible with the host's NVIDIA CUDA or AMD ROCm driver, following the official PyTorch installation selector.
2. Run `python -m hypercore hypercompute-status`.
3. Confirm `accelerator.available` is true and the expected device name and memory are reported.
4. Run the research command above and confirm the output provenance reports `device: cuda:0` for Kronos inference.

A GPU is only usable when physically present/attached to the machine and supported by its driver and PyTorch build. HyperCompute does not manufacture GPU capacity or rent one. No remote GPU or paid resource is provisioned.

## Output and safety

- Results are written to `ALVER_OUTPUT_DIR` (default: `./alver_output`).
- Crypto spot and USD-M perpetual data use public Binance endpoints.
- The runner is research-only. It does not place exchange orders or enable live execution.
- Forex remains disabled until a broker feed and session calendar are integrated.
- Bitcoin on-chain, CVD and order-flow inputs are read-only and best-effort; unavailable optional evidence does not stop the rest of SILO.
- Keep exchange and Bitcoin Core credentials out of GitHub and chat. Use local environment variables or a supported secret store.

## Checks

```sh
python -m compileall -q hypercore services/local_runner
python -m unittest discover -s hypercore -p 'test_*.py' -v
npx --yes tsx scripts/silo_local_runner.test.mjs
```

The legacy Kaggle/Colab notebooks remain in the repository as archived migration artifacts only. They are not active execution paths.
