const json = (data, status = 200, origin = "*") => new Response(JSON.stringify(data), {
  status,
  headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", "vary": "Origin", "access-control-allow-origin": origin, "access-control-allow-methods": "GET,POST,OPTIONS", "access-control-allow-headers": "content-type,authorization" }
});
const allowedOrigin = (request, env) => {
  const origin = request.headers.get("Origin") || "";
  const allowed = env.ALLOWED_ORIGIN || "";
  // Browser requests fail closed unless the exact production origin is configured.
  // Requests without an Origin header are server-to-server and do not need CORS.
  if (!origin) return allowed || "*";
  return allowed && origin === allowed ? allowed : null;
};
export default {
  async fetch(request, env) {
    const origin = allowedOrigin(request, env);
    if (!origin) return json({ error: "Origin not allowed; configure ALLOWED_ORIGIN" }, 403, "null");
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: { "access-control-allow-origin": origin, "access-control-allow-methods": "GET,POST,OPTIONS", "access-control-allow-headers": "content-type,authorization", "access-control-max-age": "86400", "vary": "Origin" } });
    const url = new URL(request.url);
    if (!url.pathname.startsWith("/api/")) return env.ASSETS ? env.ASSETS.fetch(request) : json({ error: "Static assets binding unavailable" }, 404, origin);
    if (url.pathname === "/api/health" && request.method === "GET") {
      if (!env.DB) return json({ status: "degraded", database: false, reportCount: 0 }, 200, origin);
      try {
        const row = await env.DB.prepare("SELECT COUNT(*) AS total FROM reports").first();
        return json({ status: "ok", database: true, reportCount: Number(row?.total || 0) }, 200, origin);
      } catch {
        return json({ status: "degraded", database: false, reportCount: 0 }, 200, origin);
      }
    }
    if (url.pathname === "/api/reports" && request.method === "GET") {
      if (!env.DB) return json({ error: "Database is not configured" }, 503, origin);
      const limit = Math.min(50, Math.max(1, Number(url.searchParams.get("limit")) || 10));
      try {
        const result = await env.DB.prepare("SELECT id, kind, created_at AS createdAt, payload FROM reports ORDER BY created_at DESC LIMIT ?").bind(limit).all();
        return json({ reports: (result.results || []).map(x => ({ id: x.id, kind: x.kind, createdAt: x.createdAt, payload: JSON.parse(x.payload) })) }, 200, origin);
      } catch {
        return json({ error: "Could not read reports" }, 500, origin);
      }
    }
    if (url.pathname === "/api/reports" && request.method === "POST") {
      if (!env.DB || !env.ALVER_INGEST_TOKEN) return json({ error: "Report ingestion is not configured" }, 503, origin);
      const auth = request.headers.get("Authorization") || "";
      if (auth !== `Bearer ${env.ALVER_INGEST_TOKEN}`) return json({ error: "Unauthorized" }, 401, origin);
      const length = Number(request.headers.get("content-length") || 0);
      if (length > 262144) return json({ error: "Payload too large" }, 413, origin);
      let raw, body;
      try {
        raw = await request.text();
        if (new TextEncoder().encode(raw).byteLength > 262144) return json({ error: "Payload too large" }, 413, origin);
        body = JSON.parse(raw);
      } catch { return json({ error: "Invalid JSON" }, 400, origin); }
      if (!body || !["research", "forecast", "portfolio"].includes(body.kind) || !body.payload || typeof body.payload !== "object" || Array.isArray(body.payload)) return json({ error: "Invalid report schema" }, 422, origin);
      const id = crypto.randomUUID();
      const createdAt = new Date().toISOString();
      try {
        await env.DB.prepare("INSERT INTO reports (id, kind, created_at, payload) VALUES (?, ?, ?, ?)").bind(id, body.kind, createdAt, JSON.stringify(body.payload)).run();
        return json({ ok: true, id, createdAt }, 201, origin);
      } catch {
        return json({ error: "Could not save report" }, 500, origin);
      }
    }
    return json({ error: "Not found" }, 404, origin);
  }
};
