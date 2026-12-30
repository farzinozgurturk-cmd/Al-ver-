import { readFileSync, writeFileSync, renameSync, existsSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { analyzeMarket } from "../src/trading/engine.ts";
import { coordinateSiloV19 } from "../src/trading/silo-v19.ts";
import { createPaperPortfolio, DEFAULT_PAPER_CONFIG, runPaperTradingCycle, summarizePaperAttribution } from "../src/trading/paper-portfolio.ts";

const raw = readFileSync(0, "utf8");
const input = JSON.parse(raw);
const candles = input.timeframes;
if (!candles?.m5 || !candles?.h1 || !candles?.h4) throw new Error("Missing 5m/1h/4h candles");
const now = Date.now();
const engine = analyzeMarket(candles, { accountEquity: 1, riskPercent: 0.5 });
const silo = coordinateSiloV19({
  symbol: input.symbol,
  venue: input.venue || "BINANCE",
  marketClass: "crypto",
  marketType: input.marketType,
  interval: input.interval,
  now,
  candles,
  engine,
  kronos: input.kronosForecast,
  onchainEvidence: input.onchainEvidence,
  cvdEvidence: input.cvdEvidence,
  orderflowEvidence: input.orderflowEvidence,
  specialistPerformance: input.specialistPerformance
});
const paperEnabled = (process.env.ALVER_PAPER_TRADING ?? "true").toLowerCase() !== "false";
let paperTrading: Record<string, unknown> = { enabled: false, mode: "RESEARCH_ONLY" };
if (paperEnabled) {
  const numericEnv = (key: string, fallback: number) => {
    const rawValue = process.env[key];
    if (rawValue === undefined || rawValue === "") return fallback;
    const value = Number(rawValue);
    if (!Number.isFinite(value)) throw new Error(key + " must be a finite number");
    return value;
  };
  const paperConfig = {
    ...DEFAULT_PAPER_CONFIG,
    startingEquity: numericEnv("ALVER_PAPER_EQUITY", DEFAULT_PAPER_CONFIG.startingEquity),
    riskPerTradePercent: numericEnv("ALVER_PAPER_RISK_PERCENT", DEFAULT_PAPER_CONFIG.riskPerTradePercent),
    maxPortfolioRiskPercent: numericEnv("ALVER_PAPER_MAX_PORTFOLIO_RISK", DEFAULT_PAPER_CONFIG.maxPortfolioRiskPercent),
    maxDailyLossPercent: numericEnv("ALVER_PAPER_MAX_DAILY_LOSS", DEFAULT_PAPER_CONFIG.maxDailyLossPercent),
    maxDrawdownPercent: numericEnv("ALVER_PAPER_MAX_DRAWDOWN", DEFAULT_PAPER_CONFIG.maxDrawdownPercent),
    maxOpenPositions: numericEnv("ALVER_PAPER_MAX_OPEN_POSITIONS", DEFAULT_PAPER_CONFIG.maxOpenPositions),
    maxNotionalPercent: numericEnv("ALVER_PAPER_MAX_NOTIONAL_PERCENT", DEFAULT_PAPER_CONFIG.maxNotionalPercent),
    feeBps: numericEnv("ALVER_PAPER_FEE_BPS", DEFAULT_PAPER_CONFIG.feeBps),
    slippageBps: numericEnv("ALVER_PAPER_SLIPPAGE_BPS", DEFAULT_PAPER_CONFIG.slippageBps)
  };
  const outputDir = process.env.ALVER_OUTPUT_DIR || "alver_output";
  const statePath = process.env.ALVER_PAPER_STATE_PATH || join(outputDir, "paper_portfolio.json");
  mkdirSync(dirname(statePath), { recursive: true });
  const portfolio = existsSync(statePath)
    ? JSON.parse(readFileSync(statePath, "utf8"))
    : createPaperPortfolio(paperConfig.startingEquity, now);
  const selected = input.interval === "5m" ? candles.m5 : input.interval === "4h" ? candles.h4 : candles.h1;
  const last = selected[selected.length - 1];
  if (!last) throw new Error("Paper trading requires a completed candle for the selected interval");
  const cycle = runPaperTradingCycle(portfolio, {
    symbol: input.symbol,
    candle: { time: last.time, open: last.open, high: last.high, low: last.low, close: last.close },
    decision: silo.decision === "LONG" || silo.decision === "SHORT" ? silo.decision : "NO_TRADE",
    plan: silo.plan,
    agentId: "silo-v1.9-coordinator",
    strategyId: "SILO-v1.9",
    now
  }, paperConfig);
  const tempStatePath = statePath + "." + process.pid + "." + now + ".tmp";
  writeFileSync(tempStatePath, JSON.stringify(cycle.portfolio, null, 2), "utf8");
  renameSync(tempStatePath, statePath);
  paperTrading = { enabled: true, mode: "PAPER", currency: cycle.portfolio.currency,
    snapshot: cycle.snapshot, attribution: summarizePaperAttribution(cycle.portfolio),
    events: cycle.events, statePath };
}

const output = {
  symbol: input.symbol,
  venue: input.venue || "BINANCE",
  marketType: input.marketType,
  interval: input.interval,
  generatedAt: new Date(now).toISOString(),
  engine,
  silo,
  provenance: input.provenance,
  onchainEvidence: input.onchainEvidence ?? { status: "unavailable", provider: "mempool.space", warnings: ["No on-chain payload supplied"] },
  cvdEvidence: input.cvdEvidence ?? { status: "unavailable", provider: "Binance public aggregate trades", symbol: input.symbol, marketType: input.marketType || "spot", windowTrades: 0, takerBuyQuote: 0, takerSellQuote: 0, deltaQuote: 0, deltaPercent: 0, signal: "BALANCED", observedAt: new Date(now).toISOString() },
  orderflowEvidence: input.orderflowEvidence ?? { status: "unavailable", provider: "Binance public market data", warnings: ["No Order Flow payload supplied"] },
  researchOnly: true,
  executionEnabled: false,
  paperTrading
};
process.stdout.write(JSON.stringify(output));
