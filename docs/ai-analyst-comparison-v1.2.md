# External AI Analyst Evaluation — Al ver v1.2

Status: ChainGPT AI Signal API adapter implemented in the repository as a secondary research source. Live API test and comparative accuracy test NOT completed.

## Candidates reviewed

### ChainGPT AI Signal API
- Official API reference: https://help.chaingpt.org/article/dev-docs-b2b-saas-api-and-sdk-ai-signal-api-reference-api
- REST endpoint: POST https://api.chaingpt.org/ai-signal/details
- Provides structured bullish, bearish, and neutral signals plus token-level market context and filters.
- Requires a ChainGPT API key and sufficient account credits.
- This is the documented AI Signal API; it must not be confused with the separate ChainGPT AI Trading Assistant product or assumed to reproduce that product's chart-analysis features.
- Al ver adapter: src/trading/chaingpt.ts
- Server-side only. API key must be stored as a deployment secret and never committed or exposed to clients.

### Wick AI
- Official product: https://wickapp.io/crypto
- Reads user-submitted chart screenshots and returns trend/confidence, support/resistance, bullish and bearish scenarios, and an example trade plan.
- No public developer API for automated Al ver integration was identified in the reviewed documentation.

### ChartEdge AI
- Official product: https://chartedge.app/crypto-chart-analysis
- Reads submitted chart screenshots and returns bias, structure, levels, patterns, entry, stop and targets.
- No public developer API for automated Al ver integration was identified in the reviewed documentation.

## Validation still required

Feature descriptions and vendor confidence scores are not evidence of predictive accuracy. A fair comparison requires identical BTCUSDT and ETHUSDT market snapshots at the same timestamps, with outputs recorded before future candles are revealed.

1. Use identical, timestamped BTCUSDT and ETHUSDT candles for 5m, 1h and 4h.
2. Preserve Al ver and ChainGPT outputs with timestamps.
3. Evaluate at least 100 out-of-sample observations where possible.
4. Score directional accuracy, precision, recall, calibration/Brier score, profit factor, expectancy, maximum drawdown and no-trade quality.
5. Include fees, spread, slippage and funding; avoid look-ahead bias and duplicate overlapping signals.
6. Run paper trading after historical validation.

## Integration decision

Keep Al ver's deterministic multi-timeframe engine as the primary baseline. ChainGPT AI Signal is an optional secondary research input only. A bullish/bearish ChainGPT sentiment must never directly create a LONG/SHORT order. If the providers disagree or ChainGPT is unavailable, the combined decision must remain FLAT / no-trade pending explicit policy and testing. No order execution is authorized by this integration.

## Current implementation boundary

The TypeScript adapter and this documentation are committed to GitHub. The adapter has not yet been connected to Floot's application backend, configured with a secret, or tested against a live ChainGPT account. No claim of predictive accuracy is made.
