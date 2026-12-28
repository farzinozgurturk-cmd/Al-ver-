import test from "node:test";
import assert from "node:assert/strict";
import { normalizeAlert, safeEqual } from "./server.mjs";

const token = "test-token-that-is-at-least-thirty-two-characters";
const now = Date.parse("2026-12-29T12:00:00.000Z");
const payload = {
  source: "tradingview", symbol: "BTCUSDT", exchange: "BINANCE",
  timeframe: "5", direction: "LONG", close: "90000",
  alertId: "tv-001", firedAt: "2026-12-29T11:59:30.000Z"
};

test("authentication is disabled by default; fresh alerts remain research-only", () => {
  const result = normalizeAlert(payload, undefined, now);
  assert.equal(result.symbol, "BTCUSDT");
  assert.equal(result.close, 90000);
  assert.equal(result.direction, "LONG");
  assert.equal(result.researchOnly, true);
});

test("optional authentication can be enabled explicitly", () => {
  assert.throws(() => normalizeAlert(payload, token, now, true), /unauthorized/);
  const authenticated = normalizeAlert({ ...payload, token }, token, now, true);
  assert.equal(authenticated.researchOnly, true);
  assert.throws(() => normalizeAlert({ ...payload, token: "wrong" }, token, now, true), /unauthorized/);
});

test("rejects invalid direction and stale alert even with authentication disabled", () => {
  assert.throws(() => normalizeAlert({ ...payload, direction: "BUY" }, undefined, now), /invalid_direction/);
  assert.throws(() => normalizeAlert({ ...payload, firedAt: "2026-12-29T11:00:00.000Z" }, undefined, now), /stale_or_invalid_timestamp/);
});

test("compares secrets without accepting unequal values", () => {
  assert.equal(safeEqual("same", "same"), true);
  assert.equal(safeEqual("same", "different"), false);
});
