/**
 * Al ver v1.9 — instrument-aware position sizing.
 * Requires broker/exchange contract metadata supplied by a trusted server adapter.
 * Does not submit orders and never interprets engine positionUnits as broker lots.
 */
export interface ContractRiskMetadata {
  symbol: string;
  tickSize: number;
  tickValuePerLot: number;
  lotStep: number;
  minLot: number;
  maxLot: number;
  estimatedRoundTripCostPerLot?: number;
}
export interface RiskSizingInput {
  equity: number;
  riskPercent: number;
  entry: number;
  stopLoss: number;
  contract: ContractRiskMetadata;
  maxRiskPercent?: number;
}
export interface RiskSizingResult {
  approved: boolean;
  lots: number;
  riskBudget: number;
  estimatedLossAtStop: number;
  actualRiskPercent: number;
  warnings: string[];
}
const finitePositive = (n: number) => Number.isFinite(n) && n > 0;
export function calculateBrokerPositionSize(i: RiskSizingInput): RiskSizingResult {
  const c = i.contract;
  if (!c.symbol.trim() || ![c.tickSize,c.tickValuePerLot,c.lotStep,c.minLot,c.maxLot].every(finitePositive) ||
      c.maxLot < c.minLot || !finitePositive(i.equity) || !finitePositive(i.entry) ||
      !finitePositive(i.stopLoss) || i.entry === i.stopLoss) throw new Error("Invalid account, price or contract metadata");
  const cap = Math.min(1, i.maxRiskPercent ?? 1);
  if (!Number.isFinite(i.riskPercent) || i.riskPercent <= 0 || i.riskPercent > cap)
    throw new Error("Requested risk exceeds the configured hard cap");
  const distanceTicks = Math.abs(i.entry - i.stopLoss) / c.tickSize;
  const cost = Math.max(0, c.estimatedRoundTripCostPerLot ?? 0);
  const lossPerLot = distanceTicks * c.tickValuePerLot + cost;
  if (!finitePositive(lossPerLot)) throw new Error("Cannot calculate loss per lot");
  const budget = i.equity * i.riskPercent / 100;
  const rawLots = budget / lossPerLot;
  const lots = Math.floor((Math.min(rawLots, c.maxLot) + 1e-12) / c.lotStep) * c.lotStep;
  const rounded = Number(lots.toFixed(8));
  const estimated = rounded * lossPerLot;
  const actualPct = estimated / i.equity * 100;
  const warnings: string[] = [];
  if (rounded < c.minLot) warnings.push("ریسک مجاز برای حداقل حجم قرارداد کافی نیست");
  if (rawLots > c.maxLot) warnings.push("حجم به سقف مجاز قرارداد محدود شد");
  return { approved: rounded >= c.minLot && actualPct <= cap + 1e-9, lots: rounded,
    riskBudget: budget, estimatedLossAtStop: estimated, actualRiskPercent: actualPct, warnings };
}
