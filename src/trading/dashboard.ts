/**
 * Al ver v1.9 — UI-neutral dashboard view models.
 * The Floot UI can render these contracts without importing server secrets.
 */
import type { SiloResult } from "./silo";
import type { AgentReport } from "./specialist-agents";
import type { StrategyMetrics } from "./learning";
export interface DashboardMarketStatus { market: "forex" | "crypto"; connected: boolean; lastUpdate: number | null; source: string; warning?: string; }
export interface AlverDashboardSnapshot {
  generatedAt: number;
  markets: DashboardMarketStatus[];
  decision: SiloResult["decision"];
  score: number;
  confidence: number;
  reasons: string[];
  warnings: string[];
  agents: AgentReport[];
  strategyMetrics: StrategyMetrics[];
  forecast?: { generatedAt: string; candles: Array<{ time:number; open:number; high:number; low:number; close:number }>; researchOnly: true };
}
export function buildDashboardSnapshot(input: Omit<AlverDashboardSnapshot,"generatedAt">, now=Date.now()): AlverDashboardSnapshot {
  if (!Number.isFinite(now) || now<=0) throw new Error("Invalid dashboard timestamp");
  return { ...input, generatedAt: now, markets: input.markets.map(m=>({...m})),
    reasons:[...input.reasons], warnings:[...input.warnings], agents:input.agents.map(a=>({...a,
      reasons:[...a.reasons],warnings:[...a.warnings]})), strategyMetrics:input.strategyMetrics.map(m=>({...m})) };
}
