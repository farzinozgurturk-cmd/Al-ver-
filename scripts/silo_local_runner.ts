import { readFileSync } from "node:fs";
import { analyzeMarket } from "../src/trading/engine.ts";
import { coordinateSiloV19 } from "../src/trading/silo-v19.ts";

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
  executionEnabled: false
};
process.stdout.write(JSON.stringify(output));
