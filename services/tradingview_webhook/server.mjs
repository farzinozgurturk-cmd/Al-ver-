import http from "node:http";
import { timingSafeEqual } from "node:crypto";
import { pathToFileURL } from "node:url";

const MAX_BODY_BYTES = 16 * 1024;
const MAX_AGE_MS = 5 * 60_000;
const RATE_WINDOW_MS = 60_000;
const RATE_LIMIT = 60;

export function safeEqual(a, b) {
  const left = Buffer.from(String(a ?? ""));
  const right = Buffer.from(String(b ?? ""));
  return left.length === right.length && timingSafeEqual(left, right);
}

export function normalizeAlert(input, expectedToken, now = Date.now(), authEnabled = false) {
  if (!input || typeof input !== "object" || Array.isArray(input)) throw new Error("invalid_json_object");
  if (authEnabled) {
    if (!expectedToken || expectedToken.length < 32) throw new Error("server_token_not_configured");
    if (!safeEqual(input.token, expectedToken)) throw new Error("unauthorized");
  }
  if (input.source !== "tradingview" || !String(input.symbol ?? "").trim() ||
      !String(input.exchange ?? "").trim() || !String(input.timeframe ?? "").trim() ||
      !String(input.alertId ?? "").trim()) throw new Error("incomplete_alert_identity");
  if (!["LONG", "SHORT", "FLAT"].includes(input.direction)) throw new Error("invalid_direction");
  const close = Number(input.close);
  if (!Number.isFinite(close) || close <= 0) throw new Error("invalid_close");
  const fired = Date.parse(input.firedAt ?? "");
  if (!Number.isFinite(fired) || fired > now + 30_000 || now - fired > MAX_AGE_MS)
    throw new Error("stale_or_invalid_timestamp");
  return {
    provider: "tradingview",
    symbol: String(input.symbol).trim(),
    venue: String(input.exchange).trim(),
    timeframe: String(input.timeframe).trim(),
    direction: input.direction,
    close,
    alertId: String(input.alertId).trim(),
    firedAt: new Date(fired).toISOString(),
    strategy: typeof input.strategy === "string" ? input.strategy.slice(0, 120) : undefined,
    receivedAt: now,
    researchOnly: true
  };
}

function send(res, status, body) {
  res.writeHead(status, { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" });
  res.end(JSON.stringify(body));
}

function allowedForwardUrl(value) {
  try {
    const url = new URL(value);
    return url.protocol === "https:" || ["localhost", "127.0.0.1", "::1"].includes(url.hostname);
  } catch { return false; }
}

export function createHandler({ env = process.env, fetchImpl = fetch, now = () => Date.now() } = {}) {
  const seen = new Map();
  const rates = new Map();
  return async (req, res) => {
    const url = new URL(req.url ?? "/", "http://localhost");
    if (req.method === "GET" && url.pathname === "/health") {
      const authEnabled = env.TRADINGVIEW_AUTH_ENABLED === "true";
      const tokenReady = !authEnabled || Boolean(env.TRADINGVIEW_WEBHOOK_TOKEN && env.TRADINGVIEW_WEBHOOK_TOKEN.length >= 32);
      const forwardingReady = Boolean(env.ALVER_SILO_INGEST_URL && allowedForwardUrl(env.ALVER_SILO_INGEST_URL) && env.ALVER_SILO_INGEST_TOKEN);
      const ready = tokenReady && forwardingReady;
      return send(res, ready ? 200 : 503, { ok: ready, service: "alver-tradingview-webhook", authEnabled, forwardingConfigured: forwardingReady, researchOnly: true });
    }
    if (req.method !== "POST" || url.pathname !== "/webhook")
      return send(res, 404, { error: "not_found" });

    const ip = req.socket.remoteAddress ?? "unknown";
    const current = now();
    const recent = (rates.get(ip) ?? []).filter(t => current - t < RATE_WINDOW_MS);
    if (recent.length >= RATE_LIMIT) return send(res, 429, { error: "rate_limited" });
    recent.push(current);
    rates.set(ip, recent);

    let raw = "";
    let bytes = 0;
    try {
      for await (const chunk of req) {
        bytes += chunk.length;
        if (bytes > MAX_BODY_BYTES) return send(res, 413, { error: "payload_too_large" });
        raw += chunk.toString("utf8");
      }
      const payload = JSON.parse(raw);
      const normalized = normalizeAlert(payload, env.TRADINGVIEW_WEBHOOK_TOKEN, current, env.TRADINGVIEW_AUTH_ENABLED === "true");
      const previous = seen.get(normalized.alertId);
      if (previous && previous > current) return send(res, 409, { error: "duplicate_alert" });

      if (!env.ALVER_SILO_INGEST_URL || !allowedForwardUrl(env.ALVER_SILO_INGEST_URL) || !env.ALVER_SILO_INGEST_TOKEN)
        return send(res, 503, { error: "silo_forwarding_not_configured" });

      const controller = new AbortController();
      const timeout = setTimeout(() => controller.abort(), 5000);
      let forwarded;
      try {
        forwarded = await fetchImpl(env.ALVER_SILO_INGEST_URL, {
          method: "POST",
          headers: { "content-type": "application/json", authorization: `Bearer ${env.ALVER_SILO_INGEST_TOKEN}`, "idempotency-key": normalized.alertId },
          body: JSON.stringify(normalized),
          signal: controller.signal
        });
      } catch {
        return send(res, 502, { error: "silo_forward_failed" });
      } finally { clearTimeout(timeout); }
      if (!forwarded.ok) return send(res, 502, { error: "silo_rejected_alert", downstreamStatus: forwarded.status });

      seen.set(normalized.alertId, current + RATE_WINDOW_MS);
      for (const [key, expires] of seen) if (expires <= current) seen.delete(key);
      return send(res, 202, { accepted: true, alertId: normalized.alertId, researchOnly: true, forwarded: true });
    } catch (error) {
      const reason = error instanceof Error ? error.message : "invalid_request";
      const status = reason === "unauthorized" ? 401 : reason === "server_token_not_configured" ? 503 : 400;
      return send(res, status, { error: reason });
    }
  };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const server = http.createServer(createHandler());
  const port = Number(process.env.PORT ?? 8080);
  server.listen(port, "0.0.0.0", () => console.log(`Al ver TradingView webhook listening on ${port}`));
}
