/**
 * Al ver v1.9 — deterministic open-trade lifecycle manager.
 * Pure state transitions only; persistence and broker execution are adapters.
 */
export type ManagedTradeStatus = "open" | "partial" | "closed" | "stopped";
export interface ManagedTrade {
  id: string; symbol: string; direction: "LONG" | "SHORT";
  entry: number; stopLoss: number; targets: number[];
  remainingFraction: number; realizedR: number; nextTarget: number;
  status: ManagedTradeStatus; openedAt: number; updatedAt: number;
}
export interface TradeUpdate {
  trade: ManagedTrade;
  events: Array<"stop_hit" | "target_hit" | "trade_closed" | "invalid_price">;
}
export function createManagedTrade(input: Omit<ManagedTrade, "remainingFraction" | "realizedR" | "nextTarget" | "status" | "updatedAt">): ManagedTrade {
  if (!input.id.trim() || !input.symbol.trim() || !Number.isFinite(input.entry) || input.entry <= 0 ||
      !Number.isFinite(input.stopLoss) || input.stopLoss <= 0 || input.entry === input.stopLoss ||
      !input.targets.length || input.targets.some((t, i) => !Number.isFinite(t) || t <= 0 || (i > 0 && (input.direction === "LONG" ? t <= input.targets[i - 1] : t >= input.targets[i - 1]))) ||
      !Number.isFinite(input.openedAt) ||
      (input.direction === "LONG" ? input.stopLoss >= input.entry || input.targets.some(t => t <= input.entry) :
        input.stopLoss <= input.entry || input.targets.some(t => t >= input.entry)))
    throw new Error("Invalid trade plan");
  return { ...input, targets: [...input.targets], remainingFraction: 1, realizedR: 0,
    nextTarget: 0, status: "open", updatedAt: input.openedAt };
}
export function updateManagedTrade(trade: ManagedTrade, price: number, now: number,
  partialCloseFraction = 1 / Math.max(1, trade.targets.length)): TradeUpdate {
  if (!Number.isFinite(price) || price <= 0 || !Number.isFinite(now) || now < trade.updatedAt)
    return { trade, events: ["invalid_price"] };
  if (trade.status === "closed" || trade.status === "stopped") return { trade, events: [] };
  const risk = Math.abs(trade.entry - trade.stopLoss);
  const stopHit = trade.direction === "LONG" ? price <= trade.stopLoss : price >= trade.stopLoss;
  if (stopHit) {
    const loss = -trade.remainingFraction;
    return { trade: { ...trade, remainingFraction: 0, realizedR: trade.realizedR + loss,
      status: "stopped", updatedAt: now }, events: ["stop_hit", "trade_closed"] };
  }
  const target = trade.targets[trade.nextTarget];
  const targetHit = target !== undefined && (trade.direction === "LONG" ? price >= target : price <= target);
  if (!targetHit) return { trade: { ...trade, updatedAt: now }, events: [] };
  const fraction = trade.nextTarget === trade.targets.length - 1 ? trade.remainingFraction :
    Math.min(trade.remainingFraction, Math.max(0, Math.min(1, partialCloseFraction)));
  const reward = Math.abs(target - trade.entry) / risk;
  const remaining = Math.max(0, trade.remainingFraction - fraction);
  const next = trade.nextTarget + 1;
  const closed = remaining <= 1e-9 || next >= trade.targets.length;
  return { trade: { ...trade, remainingFraction: closed ? 0 : remaining,
    realizedR: trade.realizedR + fraction * reward, nextTarget: next,
    status: closed ? "closed" : "partial", updatedAt: now },
    events: closed ? ["target_hit", "trade_closed"] : ["target_hit"] };
}
