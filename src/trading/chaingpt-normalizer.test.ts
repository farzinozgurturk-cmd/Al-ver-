import test from "node:test";
import assert from "node:assert/strict";
import { normalizeChainGptForSilo } from "./chaingpt-normalizer";

const now = Date.parse("2026-12-28T12:05:00.000Z");
const response = (rows: unknown[]) => ({ data: { data: rows } }) as never;

test("normalizes a fresh exact crypto symbol to a conservative SILO opinion", () => {
  const out = normalizeChainGptForSilo(response([{
    id: "s1", sentiment: "bullish", recordedAt: "2026-12-28T12:04:00.000Z",
    coin: { symbol: "BTC" }
  }]), { symbol: "BTCUSDT", marketClass: "crypto", now });
  assert.equal(out.length, 1);
  assert.equal(out[0].direction, "LONG");
  assert.equal(out[0].scope, "instrument_sentiment");
  assert.equal(out[0].confidence, 45);
});

test("rejects stale, future, mismatched and Forex signals", () => {
  const rows = [
    { sentiment: "bullish", recordedAt: "2026-12-28T11:00:00.000Z", coin: { symbol: "BTC" } },
    { sentiment: "bullish", recordedAt: "2026-12-28T12:06:00.000Z", coin: { symbol: "BTC" } },
    { sentiment: "bullish", recordedAt: "2026-12-28T12:04:00.000Z", coin: { symbol: "ETH" } }
  ];
  assert.equal(normalizeChainGptForSilo(response(rows), { symbol: "BTCUSDT", marketClass: "crypto", now }).length, 0);
  assert.equal(normalizeChainGptForSilo(response(rows), { symbol: "BTCUSD", marketClass: "forex", now }).length, 0);
});

test("conflicting signals at the newest timestamp abstain", () => {
  const out = normalizeChainGptForSilo(response([
    { id: "a", sentiment: "bullish", recordedAt: "2026-12-28T12:04:00.000Z", coin: { symbol: "BTC" } },
    { id: "b", sentiment: "bearish", recordedAt: "2026-12-28T12:04:00.000Z", coin: { symbol: "BTC" } }
  ]), { symbol: "BTCUSDT", marketClass: "crypto", now });
  assert.equal(out[0].direction, "FLAT");
});
