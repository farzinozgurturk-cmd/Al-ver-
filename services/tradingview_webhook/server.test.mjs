import test from "node:test";
import assert from "node:assert/strict";
import { normalizeAlert, safeEqual } from "./server.mjs";

const token = "test-token-that-is-at-least-thirty-two-characters";
const now = Date.parse("2026-12-29T12:00:00.000Z");
const payload = {
  token, source: "tradingview", symbol: "BTCUSDT", exchange: "BINANCE",
  timeframe: "5", direction: "LONG", close: "90000",
  alertId: "tv-001", firedAt: "2026-12-29T11:59:30.000Z"
};

test("normalizes a fresh alert as research-only", () => {
  const result = normalizeAlert(payload, token, now);
  assert.equal(result.symbol, "BTCUSDT");
  assert.equal(result.close, 90000);
  assert.equal(result.direction, "LONG");
  assert.equal(result.researchOnly, true);
});

test("rejects bad token, invalid direction and stale alert", () => {
  assert.throws(() => normalizeAlert({ ...payload, token: "wrong" }, token, now), /unauthorized/);
  assert.throws(() => normalizeAlert({ ...payload, direction: "BUY" }, token, now), /invalid_direction/);
  assert.throws(() => normalizeAlert({ ...payload, firedAt: "2026-12-29T11:00:00.000Z" }, token, now), /stale_or_invalid_timestamp/);
});

test("compares secrets without accepting unequal values", () => {
  assert.equal(safeEqual("same", "same"), true);
  assert.equal(safeEqual("same", "different"), false);
});
