# ChainGPT → SILO integration (v1.8)

## Data contract

The integration uses ChainGPT's documented `POST /ai-signal/details` endpoint. Its signal records expose token-level sentiment (`bullish`, `bearish`, `neutral`), coin symbol, recordedAt, title/summary and market context. The API schema does not provide dependable exchange/venue or candle-interval attribution, nor a calibrated per-record confidence.

Therefore ChainGPT is admitted as **instrument-level crypto sentiment**, not as a venue/timeframe candle signal and not as a replacement for Kronos.

## Runtime path

1. A trusted backend calls `coordinateSiloWithChainGpt` from `src/trading/chaingpt-silo.ts`.
2. The backend supplies `apiKey` from its secret manager. Never place it in browser/mobile code, source control, or user-visible logs.
3. The server adapter fetches up to 10 latest records.
4. The normalizer requires an exact crypto base-symbol match and a valid `recordedAt` timestamp within the configured freshness window.
5. The newest matching signal is used. Conflicting records at the same newest timestamp become FLAT (abstain).
6. SILO caps ChainGPT's heuristic confidence at 55/100. This is a conservative software weight, **not a ChainGPT probability or measured accuracy**.
7. On API error, SILO still runs without ChainGPT and the returned status/warning makes the missing analyst visible.

Forex is intentionally excluded from this ChainGPT signal API path.

## Use

Call `coordinateSiloWithChainGpt(siloInput, { apiKey: process.env.CHAINGPT_API_KEY })` only from a server-side route/service. Do not pass the secret to the app client. The function returns the normal `SiloResult` plus a ChainGPT status:
- `used`
- `no_matching_fresh_signal`
- `unavailable`
- `not_applicable`

## Validation and release gate

Automated tests cover exact-symbol matching, stale/future rejection, Forex exclusion and conflicting newest signals. CI also type-checks the ChainGPT modules.

Still required before calling this operational in the running product:
- Configure a real ChainGPT API key and credits in the backend secret manager.
- Deploy the server-side route/service and connect it to the actual SILO invocation path.
- Verify live response parsing against the account's real API response.
- Run timestamped historical/paper comparisons against the Engine and Kronos outputs.
- Export/integrate the original Floot application source and display ChainGPT status/audit data in its UI.

No live ChainGPT request, profitability, predictive accuracy, or automatic order execution is claimed by this source integration.
