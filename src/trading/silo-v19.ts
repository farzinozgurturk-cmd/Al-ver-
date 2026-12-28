/**
 * Al ver v1.9 — integrated SILO coordinator.
 * Runs the base consensus and all ten specialist agents on each cycle.
 * Specialist risk veto can downgrade a trade; no research agent can force entry.
 */
import { coordinateSilo, type SiloInput, type SiloResult } from "./silo";
import { runSpecialistAgents, applySpecialistSafetyGate, type AgentReport, type NewsEvidence, type OnChainEvidence, type CvdEvidence } from "./specialist-agents";

export interface SiloV19Input extends SiloInput { newsEvidence?: NewsEvidence[]; onchainEvidence?: OnChainEvidence; cvdEvidence?: CvdEvidence; }
export interface SiloV19Result extends SiloResult { specialistAgents: AgentReport[]; }

export function coordinateSiloV19(input:SiloV19Input):SiloV19Result {
  const base=coordinateSilo(input);
  const specialistAgents=runSpecialistAgents({
    symbol:input.symbol,
    marketClass:input.marketClass,
    now:input.now,
    candles:input.candles,
    analysis:input.engine,
    news:input.newsEvidence,
    onchain:input.onchainEvidence,
    cvd:input.cvdEvidence
  });
  const gated=applySpecialistSafetyGate(base,specialistAgents);
  return {...gated,specialistAgents};
}
