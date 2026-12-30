import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
const html = readFileSync(new URL("../dashboard/index.html", import.meta.url), "utf8");
const match = html.match(/<script>([\s\S]*?)<\/script>/);
assert.ok(match, "dashboard script exists");
new Function(match[1]);
for (const required of ["paper_portfolio.json", "PAPER ONLY", "positions", "closedTrades", "riskbar", "dailybar", "ddbar"]) {
  assert.ok(html.includes(required), "missing dashboard feature: " + required);
}
assert.ok(match[1].includes("function esc("), "imported portfolio values must be escaped");
assert.ok(!/fetch\s*\(/.test(match[1]), "dashboard must not make network requests");
console.log("Al ver dashboard smoke test passed.");
