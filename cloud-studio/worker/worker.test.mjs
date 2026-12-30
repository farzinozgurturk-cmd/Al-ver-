import test from "node:test";
import assert from "node:assert/strict";
import worker from "./index.mjs";

function envWithDb() {
  const rows = [];
  const DB = {
    prepare(sql) {
      let args = [];
      return {
        bind(...values) { args = values; return this; },
        async first() { return { total: rows.length }; },
        async all() { return { results: rows.slice(-args[0]).reverse() }; },
        async run() { rows.push({ id: args[0], kind: args[1], created_at: args[2], payload: args[3] }); return { success: true }; }
      };
    }
  };
  return { DB, ALVER_INGEST_TOKEN: "test-secret", rows };
}
const request = (path, method = "GET", body, headers = {}) => new Request("https://alver.test" + path, { method, headers: { ...(body ? { "content-type": "application/json" } : {}), ...headers }, body: body ? JSON.stringify(body) : undefined });

test("health reports configured database", async () => {
  const env = envWithDb();
  const res = await worker.fetch(request("/api/health"), env);
  assert.equal(res.status, 200);
  assert.equal((await res.json()).database, true);
});
test("ingestion rejects missing token", async () => {
  const res = await worker.fetch(request("/api/reports", "POST", { kind: "forecast", payload: { symbol: "BTCUSDT" } }), envWithDb());
  assert.equal(res.status, 401);
});
test("ingestion accepts authorized forecast and list returns it", async () => {
  const env = envWithDb();
  const body = { kind: "forecast", payload: { symbol: "BTCUSDT", timeframe: "1h" } };
  const res = await worker.fetch(request("/api/reports", "POST", body, { authorization: "Bearer test-secret" }), env);
  assert.equal(res.status, 201);
  const list = await worker.fetch(request("/api/reports?limit=5"), env);
  const data = await list.json();
  assert.equal(data.reports.length, 1);
  assert.equal(data.reports[0].payload.symbol, "BTCUSDT");
});
test("ingestion rejects unsupported report kinds", async () => {
  const env = envWithDb();
  const res = await worker.fetch(request("/api/reports", "POST", { kind: "order", payload: {} }, { authorization: "Bearer test-secret" }), env);
  assert.equal(res.status, 422);
});
test("origin allowlist blocks foreign browser origins", async () => {
  const env = { ...envWithDb(), ALLOWED_ORIGIN: "https://studio.example" };
  const res = await worker.fetch(request("/api/health", "GET", undefined, { origin: "https://evil.example" }), env);
  assert.equal(res.status, 403);
});

test("browser requests fail closed when no exact origin is configured", async () => {
  const env = envWithDb();
  const res = await worker.fetch(request("/api/health", "GET", undefined, { origin: "https://studio.example" }), env);
  assert.equal(res.status, 403);
});

test("ingestion enforces the byte limit even without content-length", async () => {
  const env = envWithDb();
  const raw = JSON.stringify({ kind: "research", payload: { text: "x".repeat(263000) } });
  const req = new Request("https://alver.test/api/reports", {
    method: "POST",
    headers: { authorization: "Bearer test-secret", "content-type": "application/json" },
    body: raw
  });
  const res = await worker.fetch(req, env);
  assert.equal(res.status, 413);
});
