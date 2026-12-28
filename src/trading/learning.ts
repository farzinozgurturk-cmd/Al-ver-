/**
 * SILO learning journal — v1.5.
 * Records outcomes and evaluates strategy performance without silently
 * changing live strategy weights. Promotion requires a separately approved,
 * out-of-sample validation process.
 */
export type LearningMarket = "forex" | "crypto";
export type LearningDecision = "LONG" | "SHORT" | "NO_TRADE";
export interface TradeOutcomeRecord {
  id: string;
  strategyId: string;
  market: LearningMarket;
  symbol: string;
  venue: string;
  timeframe: string;
  decision: LearningDecision;
  evaluatedAt: number;
  entry?: number;
  exit?: number;
  netR?: number;
  feesR?: number;
  slippageR?: number;
  outcome: "win" | "loss" | "breakeven" | "no_trade" | "pending";
  tags: string[];
}
export interface StrategyMetrics {
  strategyId: string;
  market: LearningMarket;
  evaluated: number;
  wins: number;
  losses: number;
  breakeven: number;
  winRate: number;
  expectancyR: number;
  averageNetR: number;
}
export function summarizeStrategy(records: TradeOutcomeRecord[], strategyId: string, market: LearningMarket): StrategyMetrics {
  const selected = records.filter(r => r.strategyId === strategyId && r.market === market && r.outcome !== "pending" && r.outcome !== "no_trade");
  const wins = selected.filter(r => r.outcome === "win").length;
  const losses = selected.filter(r => r.outcome === "loss").length;
  const breakeven = selected.filter(r => r.outcome === "breakeven").length;
  const values = selected.map(r => (r.netR ?? 0) - (r.feesR ?? 0) - (r.slippageR ?? 0));
  const averageNetR = values.length ? values.reduce((a, b) => a + b, 0) / values.length : 0;
  return { strategyId, market, evaluated: selected.length, wins, losses, breakeven,
    winRate: selected.length ? wins / selected.length : 0, expectancyR: averageNetR, averageNetR };
}
export function isEligibleForReview(metrics: StrategyMetrics, minimumTrades = 100): boolean {
  return metrics.evaluated >= Math.max(100, minimumTrades) && Number.isFinite(metrics.expectancyR);
}
