/**
 * Al ver v1.9 — integrated SILO coordinator.
 * Runs the base consensus and all eight specialist agents on each cycle.
 * Specialist risk veto can downgrade a trade; no research agent can force entry.
 */
import { coordinateSilo, type SiloInput } from "./silo";
import { runSpecialistAgents, applySpecialistSafetyGate, type AgentReport, type NewsEvidence } from "./specialist-agents";

export interface SiloV19Input extends SiloInput { newsEvidence?: NewsEvidence[]; }
export interface SiloV19Result {
  decision: "LONG" | "SHORT" | "NO_TRADE";
  score: number;
  confidence: number;
  reasons: string[];
  warnings: string[];
  specialists: SiloV19Result["specialists"];
  plan?: ReturnType<typeof coordinateSilo>["plan"];
  audit: ReturnType<typeof coordinateSilo>["audit"];
  specialistAgents: AgentReport[];
}
export function coordinateSiloV19(input:SiloV19Input):SiloV19Result {
  const base=coordinateSilo(input);
  const specialistAgents=runSpecialistAgents({
    symbol:input.symbol,
    marketClass:input.marketClass,
    now:input.now,
    candles:input.candles,
    analysis:input.engine,
    news:input.newsEvidence
  });
  const gated=applySpecialistSafetyGate(base,specialistAgents);
  return {...gated,specialistAgents};
}
