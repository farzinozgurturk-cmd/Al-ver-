import assert from "node:assert/strict";
import { createPaperPortfolio, DEFAULT_PAPER_CONFIG, runPaperTradingCycle,
  snapshotPaperPortfolio, triggerPaperEmergencyStop, resumePaperTrading, summarizePaperAttribution } from "../src/trading/paper-portfolio.ts";

const cfg = { ...DEFAULT_PAPER_CONFIG, startingEquity: 10_000 };
const plan = { direction: "LONG" as const, entry: 100, stopLoss: 95, targets: [105, 110],
  riskAmount: 50, riskPerUnit: 5, positionUnits: 10, rewardRisk: [1, 2] };
const candle = (time, open, high, low, close) => ({ time, open, high, low, close });
let p = createPaperPortfolio(10_000, 1_700_000_000_000);
let r = runPaperTradingCycle(p, { symbol: "BTCUSDT", candle: candle(1_700_000_000_000,100,101,99,100),
  decision: "LONG", plan, now: 1_700_000_000_001 }, cfg);
assert.equal(r.events[0].type, "OPENED");
assert.equal(r.portfolio.positions.length, 1);
assert.ok(Math.abs(r.portfolio.positions[0].riskAtStop - 50) < 1e-8);
r = runPaperTradingCycle(r.portfolio, { symbol: "BTCUSDT", candle: candle(1_700_000_300_000,100,106,99,105),
  decision: "NO_TRADE", now: 1_700_000_300_001 }, cfg);
assert.equal(r.events[0].type, "CLOSED");
assert.equal(r.portfolio.closedTrades[0].exitReason, "TAKE_PROFIT");
assert.ok(r.portfolio.closedTrades[0].netPnl > 0);
assert.equal(summarizePaperAttribution(r.portfolio)[0].agentId, "silo-v1.9");
assert.equal(r.portfolio.positions.length, 0);
const before = r.portfolio.lastProcessedCandleAtBySymbol.BTCUSDT;
r = runPaperTradingCycle(r.portfolio, { symbol: "BTCUSDT", candle: candle(before,100,101,99,100),
  decision: "LONG", plan, now: before + 1 }, cfg);
assert.equal(r.events[0].type, "SKIPPED");
assert.equal(r.portfolio.positions.length, 0);
r = runPaperTradingCycle(r.portfolio, { symbol: "ETHUSDT", candle: candle(before+300_000,100,101,99,100),
  decision: "LONG", plan, now: before+300_001 }, cfg);
const locked = triggerPaperEmergencyStop(r.portfolio, { ETHUSDT: 99 }, before+300_002, cfg);
assert.equal(locked.emergencyStop, true);
assert.equal(locked.positions.length, 0);
const blocked = runPaperTradingCycle(locked, { symbol: "SOLUSDT",
  candle: candle(before+600_000,100,101,99,100), decision: "LONG", plan, now: before+600_001 }, cfg);
assert.equal(blocked.events[0].type, "BLOCKED");
resumePaperTrading(locked, before+600_002);
assert.equal(locked.emergencyStop, false);
assert.ok(Number.isFinite(snapshotPaperPortfolio(locked).equity));
console.log("Al ver paper portfolio tests passed.");


let stopFirst = createPaperPortfolio(10_000, 1_700_000_000_000);
let opened = runPaperTradingCycle(stopFirst, { symbol: "BTCUSDT",
  candle: candle(1_700_000_000_000,100,101,99,100), decision: "LONG", plan, now: 1_700_000_000_001 }, cfg);
let closed = runPaperTradingCycle(opened.portfolio, { symbol: "BTCUSDT",
  candle: candle(1_700_000_300_000,100,106,94,100), decision: "NO_TRADE", now: 1_700_000_300_001 }, cfg);
assert.equal(closed.portfolio.closedTrades[0].exitReason, "STOP_LOSS");

const notionalCfg = { ...cfg, maxNotionalPercent: 15 };
let notionalPortfolio = createPaperPortfolio(10_000, 1_700_000_000_000);
const firstNotional = runPaperTradingCycle(notionalPortfolio, { symbol: "BTCUSDT",
  candle: candle(1_700_000_000_000,100,101,99,100), decision: "LONG", plan, now: 1_700_000_000_001 }, notionalCfg);
const secondNotional = runPaperTradingCycle(firstNotional.portfolio, { symbol: "ETHUSDT",
  candle: candle(1_700_000_300_000,100,101,99,100), decision: "LONG", plan, now: 1_700_000_300_001 }, notionalCfg);
const usedNotional = secondNotional.portfolio.positions.reduce((sum, p) => sum + p.entryPrice * p.quantity, 0);
assert.ok(usedNotional <= 1_500 + 1e-8, "aggregate notional must stay under portfolio cap");
const thirdNotional = runPaperTradingCycle(secondNotional.portfolio, { symbol: "SOLUSDT",
  candle: candle(1_700_000_600_000,100,101,99,100), decision: "LONG", plan, now: 1_700_000_600_001 }, notionalCfg);
assert.equal(thirdNotional.events[0].type, "BLOCKED", "no remaining portfolio notional should block another entry");
assert.equal(thirdNotional.portfolio.positions.length, 2);

let atomicStop = createPaperPortfolio(10_000, 1_700_000_000_000);
const atomicA = runPaperTradingCycle(atomicStop, { symbol: "BTCUSDT",
  candle: candle(1_700_000_000_000,100,101,99,100), decision: "LONG", plan, now: 1_700_000_000_001 }, cfg);
const atomicB = runPaperTradingCycle(atomicA.portfolio, { symbol: "ETHUSDT",
  candle: candle(1_700_000_300_000,100,101,99,100), decision: "LONG", plan, now: 1_700_000_300_001 }, cfg);
assert.throws(() => triggerPaperEmergencyStop(atomicB.portfolio, { BTCUSDT: 99 },
  1_700_000_300_002, cfg), /valid emergency-stop mark/);
assert.equal(atomicB.portfolio.positions.length, 2, "failed emergency stop must not partially close positions");
assert.equal(atomicB.portfolio.emergencyStop, false);
