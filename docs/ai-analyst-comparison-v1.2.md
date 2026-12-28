# External AI Analyst Evaluation — Al ver v1.2

Status: research completed; comparative accuracy test NOT completed; no third-party analyst selected or integrated.

## Candidates reviewed

### ChainGPT AI Trading Assistant
- Official product: https://www.chaingpt.org/ai-trading-assistant
- Official app: https://app.chaingpt.org/ai-trading-assistant
- Reports historical chart-pattern detection, predictive pattern scenarios, liquidation heatmaps, token metrics, on-chain/exchange flows and multi-timeframe charting.
- Official help says predictive pattern modeling currently covers BTC, ETH, SOL, BNB and XRP; historical pattern detection covers a much wider token set.
- App access currently indicates wallet/Web3 login and paid requests. Product scenarios are explicitly not guaranteed.
- ChainGPT publishes general Web3 LLM APIs/SDKs, but the public developer overview reviewed does not document a dedicated API endpoint for this Trading Assistant. Do not assume the general LLM API reproduces the Trading Assistant.

### Wick AI
- Official product: https://wickapp.io/crypto
- Reads user-submitted chart screenshots and returns trend/confidence, support/resistance, bullish and bearish scenarios, and an example trade plan.
- Supports crypto and other markets/timeframes according to its product page.
- No public developer API for automated Al ver integration was identified in the reviewed documentation. Screenshot workflow is not a robust live-data integration.

### ChartEdge AI
- Official product: https://chartedge.app/crypto-chart-analysis
- Reads submitted chart screenshots and returns bias, structure, levels, patterns, entry, stop and targets.
- Its documentation describes screenshot-only technical analysis; it cannot see order book, news or fundamentals from a screenshot.
- No public developer API for automated Al ver integration was identified in the reviewed documentation.

## Why no winner is selected yet

Feature descriptions and vendor confidence scores are not evidence of predictive accuracy. A fair comparison requires all candidates to analyze identical BTC/USDT and ETH/USDT chart snapshots at the same timestamps and timeframes, with outputs recorded before future candles are revealed. The results must then be scored against subsequent price movement and realistic execution costs.

## Required validation protocol

1. Use identical, timestamped BTCUSDT and ETHUSDT candles for 5m, 1h and 4h.
2. Submit the same chart snapshots to each candidate; preserve raw reports and timestamps.
3. Evaluate at least 100 out-of-sample signals per candidate where possible.
4. Score directional accuracy, precision, recall, calibration/Brier score, profit factor, expectancy, maximum drawdown and no-trade quality.
5. Include fees, spread, slippage and funding; avoid look-ahead bias and duplicate overlapping signals.
6. Run paper trading after historical validation.
7. Integrate only a candidate with a documented, authorized API and demonstrably superior out-of-sample performance. Never automate a private UI or embed user wallet credentials/API secrets.

## Integration decision

Keep Al ver's existing deterministic multi-timeframe engine as the baseline. Treat external AI outputs as optional research inputs until validation and API access are complete. No external service is currently approved as a signal source, and no order execution is authorized by this evaluation.
