# ChainGPT AI Signal integration — Al ver v1.2

## Status

The server-side adapter is implemented in `src/trading/chaingpt.ts`. It is not yet deployed or connected to the Floot application. A valid ChainGPT API key and server-side secret configuration are required before live requests can be tested.

## API used

- Base URL: `https://api.chaingpt.org`
- Endpoint: `POST /ai-signal/details`
- Authentication: `Authorization: Bearer <API_KEY>`
- Filters: chain, sentiment, tag, from, to
- Pagination: limit and offset query parameters
- Credit model documented by ChainGPT: 1 credit per up to 10 returned signals. The adapter caps each request at 10 by default.

Official API reference: https://help.chaingpt.org/article/dev-docs-b2b-saas-api-and-sdk-ai-signal-api-reference-api

## Safety and integration rules

1. Call this adapter only from a trusted server endpoint. Never bundle it into browser/mobile code.
2. Store the key in the deployment secret manager or server environment. Never commit it to GitHub or expose it in logs.
3. Treat ChainGPT results as a secondary research input. Preserve the raw response and timestamp for later evaluation.
4. Do not convert a bullish/bearish sentiment directly into LONG/SHORT. Require agreement with Al ver's deterministic engine and independent risk checks.
5. If either source is unavailable or they disagree, return FLAT / no-trade for the combined decision.
6. No order placement, wallet access, or exchange credentials are included in this integration.

## Remaining activation steps

- Configure the ChainGPT key as a server secret (not in source code).
- Add a protected backend route that calls `fetchChainGptSignals`.
- Display the provider's signal, timestamp, and source alongside Al ver's own analysis.
- Validate on identical historical snapshots and paper trading before considering it in combined decisions.

## Known limitation

The ChainGPT AI Signal API provides structured sentiment and token-level market context. It is not, by itself, proof of candle-by-candle directional accuracy or a guaranteed entry/stop/target generator. Its value must be measured out of sample.
