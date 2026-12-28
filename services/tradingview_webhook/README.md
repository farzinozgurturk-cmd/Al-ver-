# Al ver TradingView webhook receiver

A small Node.js 22 HTTP service for receiving TradingView alerts and forwarding validated observations to a separately deployed Al ver SILO intake API.

## Routes
- `GET /health`: readiness; returns 200 only when both forwarding credentials and a valid HTTPS downstream URL are configured.
- `POST /webhook`: authenticated TradingView JSON alert; forwards the normalized event to SILO and returns 202 only after downstream success.

## Required server secrets
- `TRADINGVIEW_WEBHOOK_TOKEN`: random secret, at least 32 characters. Put the same value in the TradingView alert JSON. Never commit it.
- `ALVER_SILO_INGEST_URL`: HTTPS URL of the Al ver SILO alert-ingestion route.
- `ALVER_SILO_INGEST_TOKEN`: separate bearer secret accepted by that SILO route.
- `PORT`: optional; defaults to 8080.

The SILO downstream route must accept the normalized JSON schema and the `Idempotency-Key` header. Do not set the downstream URL to an unrelated service. This repository does not yet include a deployed SILO HTTP route; until that route exists and is configured, readiness stays 503 and alerts are not acknowledged as accepted.

## TradingView alert message
Use this JSON body and replace the token placeholder with the server secret:

```json
{
  "token": "REPLACE_WITH_TRADINGVIEW_WEBHOOK_TOKEN",
  "source": "tradingview",
  "symbol": "{{ticker}}",
  "exchange": "{{exchange}}",
  "timeframe": "{{interval}}",
  "direction": "FLAT",
  "close": "{{close}}",
  "alertId": "{{time}}-{{ticker}}",
  "firedAt": "{{timenow}}",
  "strategy": "Al ver research alert"
}
```

Set the TradingView webhook URL to `https://YOUR-HOST/webhook`. The service enforces a 16 KiB body limit, 60 requests/minute/IP, a five-minute freshness window, authentication, and downstream forwarding timeout. Its in-memory duplicate cache is process-local; use durable Redis/database idempotency before production scaling.

## Safety
Research-only. This receiver never places orders, connects to a broker, or overrides SILO risk controls. It does not expose a TradingView endpoint until deployed behind HTTPS. Run `node --test server.test.mjs` from this directory.
