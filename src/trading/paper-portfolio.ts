/**
 * Al ver — deterministic paper portfolio, trade lifecycle and risk governor.
 * Simulation only: this module has no exchange client and cannot place live orders.
 */
import type { TradePlan } from "./engine";

export type PaperDirection = "LONG" | "SHORT";
export interface PaperConfig {
  startingEquity: number; riskPerTradePercent: number; maxPortfolioRiskPercent: number;
  maxDailyLossPercent: number; maxDrawdownPercent: number; maxOpenPositions: number;
  maxNotionalPercent: number; feeBps: number; slippageBps: number;
}
export interface PaperPosition {
  id: string; symbol: string; direction: PaperDirection; quantity: number; agentId: string; strategyId: string;
  entryPrice: number; stopLoss: number; targets: number[]; openedAt: number;
  entryFee: number; riskAtStop: number;
}
export interface PaperClosedTrade {
  id: string; symbol: string; direction: PaperDirection; quantity: number; agentId: string; strategyId: string;
  entryPrice: number; exitPrice: number; openedAt: number; closedAt: number;
  exitReason: "STOP_LOSS" | "TAKE_PROFIT" | "EMERGENCY_STOP";
  grossPnl: number; fees: number; netPnl: number;
}
export interface PaperPortfolio {
  schemaVersion: 1; currency: string; startingEquity: number; realizedPnl: number;
  feesPaid: number; peakEquity: number; dayStartEquity: number; dayUtc: string;
  emergencyStop: boolean; positions: PaperPosition[]; closedTrades: PaperClosedTrade[];
  lastProcessedCandleAtBySymbol: Record<string, number>; lastMarks: Record<string, number>; updatedAt: number;
}
export interface PaperCandle { time: number; open: number; high: number; low: number; close: number; }
export interface PaperCycleInput {
  symbol: string; candle: PaperCandle; decision: "LONG" | "SHORT" | "NO_TRADE";
  plan?: TradePlan; agentId?: string; strategyId?: string; now: number;
}
export interface PaperEvent {
  type: "OPENED" | "CLOSED" | "BLOCKED" | "SKIPPED";
  message: string; tradeId?: string;
}
export interface PaperSnapshot {
  equity: number; realizedEquity: number; unrealizedPnl: number; realizedPnl: number;
  feesPaid: number; openRisk: number; openPositions: number;
  dailyLossPercent: number; drawdownPercent: number; emergencyStop: boolean;
}
export const DEFAULT_PAPER_CONFIG: PaperConfig = {
  startingEquity: 10_000, riskPerTradePercent: 0.5, maxPortfolioRiskPercent: 2,
  maxDailyLossPercent: 2, maxDrawdownPercent: 5, maxOpenPositions: 5,
  maxNotionalPercent: 100, feeBps: 5, slippageBps: 3
};

const positive = (n: number) => Number.isFinite(n) && n > 0;
const validBps = (n: number) => Number.isFinite(n) && n >= 0 && n <= 500;
const utcDay = (t: number) => new Date(t).toISOString().slice(0, 10);
const sign = (d: PaperDirection) => d === "LONG" ? 1 : -1;
const adverse = (price: number, direction: PaperDirection, bps: number, isEntry: boolean) => {
  const move = bps / 10_000;
  return price * (direction === "LONG" ? (isEntry ? 1 + move : 1 - move) :
    (isEntry ? 1 - move : 1 + move));
};

export function validatePaperConfig(c: PaperConfig): void {
  if (!positive(c.startingEquity) || !positive(c.riskPerTradePercent) || c.riskPerTradePercent > 1 ||
      !positive(c.maxPortfolioRiskPercent) || c.maxPortfolioRiskPercent > 5 ||
      !positive(c.maxDailyLossPercent) || c.maxDailyLossPercent > 20 ||
      !positive(c.maxDrawdownPercent) || c.maxDrawdownPercent > 30 ||
      !Number.isInteger(c.maxOpenPositions) || c.maxOpenPositions < 1 || c.maxOpenPositions > 50 ||
      !positive(c.maxNotionalPercent) || c.maxNotionalPercent > 300 ||
      !validBps(c.feeBps) || !validBps(c.slippageBps)) {
    throw new Error("Invalid paper trading risk configuration");
  }
}

export function createPaperPortfolio(startingEquity = DEFAULT_PAPER_CONFIG.startingEquity,
  now = Date.now(), currency = "USDT"): PaperPortfolio {
  if (!positive(startingEquity) || !Number.isFinite(now) || now <= 0 || !currency.trim())
    throw new Error("Invalid paper portfolio initialization");
  return { schemaVersion: 1, currency, startingEquity, realizedPnl: 0, feesPaid: 0,
    peakEquity: startingEquity, dayStartEquity: startingEquity, dayUtc: utcDay(now),
    emergencyStop: false, positions: [], closedTrades: [], lastProcessedCandleAtBySymbol: {}, lastMarks: {}, updatedAt: now };
}

function unrealized(portfolio: PaperPortfolio, marks: Record<string, number>): number {
  return portfolio.positions.reduce((sum, p) => {
    const mark = marks[p.symbol];
    return sum + (positive(mark) ? (mark - p.entryPrice) * p.quantity * sign(p.direction) : 0);
  }, 0);
}
function equityAt(portfolio: PaperPortfolio, marks: Record<string, number> = {}): number {
  return portfolio.startingEquity + portfolio.realizedPnl - portfolio.feesPaid + unrealized(portfolio, { ...portfolio.lastMarks, ...marks });
}
function openRisk(portfolio: PaperPortfolio): number {
  return portfolio.positions.reduce((s, p) => s + p.riskAtStop, 0);
}
export function snapshotPaperPortfolio(portfolio: PaperPortfolio,
  marks: Record<string, number> = {}): PaperSnapshot {
  const combinedMarks = { ...portfolio.lastMarks, ...marks };
  const equity = equityAt(portfolio, combinedMarks);
  return { equity, realizedEquity: portfolio.startingEquity + portfolio.realizedPnl - portfolio.feesPaid,
    unrealizedPnl: unrealized(portfolio, combinedMarks), realizedPnl: portfolio.realizedPnl,
    feesPaid: portfolio.feesPaid, openRisk: openRisk(portfolio), openPositions: portfolio.positions.length,
    dailyLossPercent: Math.max(0, (portfolio.dayStartEquity - equity) / portfolio.dayStartEquity * 100),
    drawdownPercent: Math.max(0, (portfolio.peakEquity - equity) / portfolio.peakEquity * 100),
    emergencyStop: portfolio.emergencyStop };
}

function closePosition(portfolio: PaperPortfolio, position: PaperPosition, rawExit: number,
  time: number, reason: PaperClosedTrade["exitReason"], config: PaperConfig): PaperEvent {
  const exitPrice = adverse(rawExit, position.direction, config.slippageBps, false);
  const gross = (exitPrice - position.entryPrice) * position.quantity * sign(position.direction);
  const exitFee = Math.abs(exitPrice * position.quantity) * config.feeBps / 10_000;
  const totalFees = position.entryFee + exitFee;
  portfolio.realizedPnl += gross;
  portfolio.feesPaid += exitFee;
  portfolio.closedTrades.push({ id: position.id, symbol: position.symbol, direction: position.direction,
    quantity: position.quantity, agentId: position.agentId, strategyId: position.strategyId, entryPrice: position.entryPrice, exitPrice, openedAt: position.openedAt,
    closedAt: time, exitReason: reason, grossPnl: gross, fees: totalFees, netPnl: gross - totalFees });
  if (portfolio.closedTrades.length > 1000) portfolio.closedTrades.splice(0, portfolio.closedTrades.length - 1000);
  portfolio.positions = portfolio.positions.filter(p => p.id !== position.id);
  return { type: "CLOSED", tradeId: position.id,
    message: reason + " | net P&L " + (gross - totalFees).toFixed(4) };
}

function riskBlock(portfolio: PaperPortfolio, config: PaperConfig, marks: Record<string, number>): string | undefined {
  const snap = snapshotPaperPortfolio(portfolio, marks);
  if (portfolio.emergencyStop) return "Emergency stop is active";
  if (snap.dailyLossPercent >= config.maxDailyLossPercent) return "Daily loss limit reached";
  if (snap.drawdownPercent >= config.maxDrawdownPercent) return "Maximum drawdown reached";
  if (portfolio.positions.length >= config.maxOpenPositions) return "Maximum open positions reached";
  return undefined;
}

export function runPaperTradingCycle(portfolio: PaperPortfolio, input: PaperCycleInput,
  config: PaperConfig = DEFAULT_PAPER_CONFIG): { portfolio: PaperPortfolio; events: PaperEvent[]; snapshot: PaperSnapshot } {
  validatePaperConfig(config);
  const events: PaperEvent[] = [];
  const c = input.candle;
  if (!input.symbol.trim() || !Number.isFinite(input.now) || input.now <= 0 ||
      ![c.time,c.open,c.high,c.low,c.close].every(Number.isFinite) || c.time <= 0 ||
      !positive(c.open) || !positive(c.close) || !positive(c.low) || c.high < c.low ||
      c.high < Math.max(c.open,c.close) || c.low > Math.min(c.open,c.close))
    throw new Error("Invalid paper trading cycle input");
  if (portfolio.schemaVersion !== 1 || !positive(portfolio.startingEquity) ||
      !Array.isArray(portfolio.positions) || !Array.isArray(portfolio.closedTrades) ||
      !portfolio.lastProcessedCandleAtBySymbol || !portfolio.lastMarks)
    throw new Error("Unsupported or corrupt paper portfolio state");
  const symbol = input.symbol.toUpperCase();
  const lastTime = portfolio.lastProcessedCandleAtBySymbol[symbol];
  if (lastTime !== undefined && c.time <= lastTime) {
    return { portfolio, events: [{ type: "SKIPPED", message: "Duplicate or out-of-order candle ignored" }],
      snapshot: snapshotPaperPortfolio(portfolio, { [symbol]: c.close }) };
  }
  const day = utcDay(c.time);
  if (day !== portfolio.dayUtc) {
    portfolio.dayUtc = day;
    portfolio.lastMarks[symbol] = c.open;
    portfolio.dayStartEquity = equityAt(portfolio);
  }

  // Existing positions are always managed before considering a new entry.
  for (const p of [...portfolio.positions]) {
    if (p.symbol !== symbol) continue;
    const stopHit = p.direction === "LONG" ? c.low <= p.stopLoss : c.high >= p.stopLoss;
    const targetHit = p.direction === "LONG" ? p.targets.some(t => c.high >= t) : p.targets.some(t => c.low <= t);
    // If both stop and target fall inside one OHLC candle, conservatively assume stop first.
    if (stopHit) events.push(closePosition(portfolio, p, p.stopLoss, c.time, "STOP_LOSS", config));
    else if (targetHit) {
      const firstTarget = p.direction === "LONG" ? Math.min(...p.targets.filter(t => c.high >= t)) :
        Math.max(...p.targets.filter(t => c.low <= t));
      events.push(closePosition(portfolio, p, firstTarget, c.time, "TAKE_PROFIT", config));
    }
  }

  portfolio.lastProcessedCandleAtBySymbol[symbol] = c.time;
  portfolio.lastMarks[symbol] = c.close;
  portfolio.updatedAt = input.now;
  let snapshot = snapshotPaperPortfolio(portfolio);
  portfolio.peakEquity = Math.max(portfolio.peakEquity, snapshot.equity);
  snapshot = snapshotPaperPortfolio(portfolio);

  if (input.decision === "NO_TRADE" || !input.plan) return { portfolio, events, snapshot };
  const blocked = riskBlock(portfolio, config, portfolio.lastMarks);
  if (blocked) {
    events.push({ type: "BLOCKED", message: blocked });
    return { portfolio, events, snapshot };
  }
  const plan = input.plan;
  const direction = input.decision;
  if (plan.direction !== direction || !positive(plan.entry) || !positive(plan.stopLoss) ||
      !Array.isArray(plan.targets) || !plan.targets.length || plan.targets.some(t => !positive(t)) ||
      (direction === "LONG" ? plan.stopLoss >= plan.entry || plan.targets.some(t => t <= plan.entry) :
        plan.stopLoss <= plan.entry || plan.targets.some(t => t >= plan.entry))) {
    events.push({ type: "BLOCKED", message: "Signal plan failed directional price validation" });
    return { portfolio, events, snapshot };
  }
  if (portfolio.positions.some(p => p.symbol === symbol)) {
    events.push({ type: "BLOCKED", message: "A paper position for this symbol is already open" });
    return { portfolio, events, snapshot };
  }
  const entry = adverse(plan.entry, direction, config.slippageBps, true);
  const stopDistance = Math.abs(entry - plan.stopLoss);
  if (!positive(stopDistance)) {
    events.push({ type: "BLOCKED", message: "Stop distance is invalid after slippage" });
    return { portfolio, events, snapshot };
  }
  const perTradeBudget = snapshot.equity * config.riskPerTradePercent / 100;
  const expectedStopExit = adverse(plan.stopLoss, direction, config.slippageBps, false);
  const feeRate = config.feeBps / 10_000;
  const allInRiskPerUnit = Math.abs(entry - expectedStopExit) + entry * feeRate + Math.abs(expectedStopExit) * feeRate;
  // The notional ceiling applies to the whole portfolio, not independently to each position.
  const portfolioNotionalCap = snapshot.equity * config.maxNotionalPercent / 100;
  const currentNotional = portfolio.positions.reduce((sum, p) => sum + Math.abs(p.entryPrice * p.quantity), 0);
  const remainingNotional = Math.max(0, portfolioNotionalCap - currentNotional);
  const quantity = Math.min(perTradeBudget / allInRiskPerUnit, remainingNotional / entry);
  const proposedRisk = quantity * allInRiskPerUnit;
  const portfolioRiskCap = snapshot.equity * config.maxPortfolioRiskPercent / 100;
  if (!positive(quantity) || proposedRisk > perTradeBudget + 1e-8 ||
      openRisk(portfolio) + proposedRisk > portfolioRiskCap + 1e-8) {
    events.push({ type: "BLOCKED", message: "Per-trade or total portfolio risk cap would be exceeded" });
    return { portfolio, events, snapshot };
  }
  const id = symbol + "-" + c.time + "-" + direction;
  const entryFee = Math.abs(entry * quantity) * config.feeBps / 10_000;
  portfolio.feesPaid += entryFee;
  portfolio.positions.push({ id, symbol, direction, quantity,
    agentId: input.agentId?.trim() || "silo-v1.9", strategyId: input.strategyId?.trim() || "default",
    entryPrice: entry, stopLoss: plan.stopLoss, targets: [...plan.targets], openedAt: c.time, entryFee, riskAtStop: proposedRisk });
  events.push({ type: "OPENED", tradeId: id,
    message: direction + " paper position opened; risk " + proposedRisk.toFixed(4) });
  snapshot = snapshotPaperPortfolio(portfolio);
  return { portfolio, events, snapshot };
}

export function triggerPaperEmergencyStop(portfolio: PaperPortfolio, marks: Record<string, number>,
  now: number, config: PaperConfig = DEFAULT_PAPER_CONFIG): PaperPortfolio {
  validatePaperConfig(config);
  if (!Number.isFinite(now) || now <= 0) throw new Error("Invalid emergency-stop timestamp");
  for (const p of portfolio.positions) {
    if (!positive(marks[p.symbol])) throw new Error("A valid emergency-stop mark is required for " + p.symbol);
  }
  for (const p of [...portfolio.positions]) {
    closePosition(portfolio, p, marks[p.symbol], now, "EMERGENCY_STOP", config);
  }
  portfolio.lastMarks = { ...portfolio.lastMarks, ...marks };
  portfolio.emergencyStop = true;
  portfolio.updatedAt = now;
  return portfolio;
}
export function resumePaperTrading(portfolio: PaperPortfolio, now: number): PaperPortfolio {
  if (!Number.isFinite(now) || now <= 0) throw new Error("Invalid resume timestamp");
  portfolio.emergencyStop = false;
  portfolio.updatedAt = now;
  return portfolio;
}


export function summarizePaperAttribution(portfolio: PaperPortfolio): Array<{
  agentId: string; strategyId: string; closedTrades: number; wins: number; netPnl: number; fees: number;
}> {
  const groups = new Map<string, { agentId: string; strategyId: string; closedTrades: number;
    wins: number; netPnl: number; fees: number }>();
  for (const trade of portfolio.closedTrades) {
    const key = trade.agentId + "::" + trade.strategyId;
    const current = groups.get(key) ?? { agentId: trade.agentId, strategyId: trade.strategyId,
      closedTrades: 0, wins: 0, netPnl: 0, fees: 0 };
    current.closedTrades += 1;
    if (trade.netPnl > 0) current.wins += 1;
    current.netPnl += trade.netPnl;
    current.fees += trade.fees;
    groups.set(key, current);
  }
  return [...groups.values()].sort((a, b) => b.netPnl - a.netPnl);
}
