# Al ver TradingView webhook receiver

A small Node.js 22 HTTP service for receiving TradingView alerts and forwarding validated observations to a separately deployed Al ver SILO intake API.

## Authentication status

TradingView-to-receiver authentication is **disabled by default for now**, as requested. Set `TRADINGVIEW_AUTH_ENABLED=true` to enable it later; when enabled, configure `TRADINGVIEW_WEBHOOK_TOKEN` (at least 32 characters) and include the same token in the TradingView alert JSON.

With authentication disabled, do not expose this endpoint publicly without an additional access-control layer. Keep HTTPS, network-level rate limiting/WAF and monitoring in front of it. Payload validation, freshness checks, size limits, per-IP rate limits and duplicate protection remain enabled.

## Routes
- `GET /health`: readiness; reports whether optional TradingView authentication is enabled and whether downstream SILO forwarding is configured.
- `POST /webhook`: validates a TradingView JSON alert and forwards it to SILO; returns 202 only after downstream success.

## Required server configuration
- `ALVER_SILO_INGEST_URL`: HTTPS URL of the Al ver SILO alert-ingestion route.
- `ALVER_SILO_INGEST_TOKEN`: separate bearer secret accepted by that SILO route. This protects the internal receiver-to-SILO connection and remains required even while TradingView-facing authentication is disabled.
- `TRADINGVIEW_AUTH_ENABLED`: optional; defaults to `false`. Set to `true` only when intentionally enabling TradingView-facing authentication.
- `TRADINGVIEW_WEBHOOK_TOKEN`: required only when `TRADINGVIEW_AUTH_ENABLED=true`; never commit it.
- `PORT`: optional; defaults to 8080.

The SILO downstream route must accept the normalized JSON schema and the `Idempotency-Key` header. Do not set the downstream URL to an unrelated service. This repository does not yet include a deployed SILO HTTP route; until that route exists and is configured, readiness stays 503 and alerts are not acknowledged as accepted.

## TradingView alert message (authentication disabled)

```json
{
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

Set the TradingView webhook URL to `https://YOUR-HOST/webhook` only after a protected HTTPS deployment and end-to-end test. The service enforces a 16 KiB body limit, 60 requests/minute/IP, a five-minute freshness window and downstream forwarding timeout. Its in-memory duplicate cache is process-local; use durable Redis/database idempotency before production scaling.

## Safety
Research-only. This receiver never places orders, connects to a broker, or overrides SILO risk controls. It does not expose a TradingView endpoint until deployed behind HTTPS and a suitable external access-control layer. Run `node --test server.test.mjs` from this directory.
