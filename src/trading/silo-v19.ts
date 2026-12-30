/**
 * Al ver v1.9 — integrated SILO coordinator.
 * Runs the base consensus and all nine specialist agents on each cycle.
 * Specialist risk veto can downgrade a trade; no research agent can force entry.
 */
import { coordinateSilo, type SiloInput, type SiloResult } from "./silo";
import { runSpecialistAgents, applySpecialistSafetyGate, type AgentReport, type NewsEvidence, type OnChainEvidence, type OrderFlowEvidence, type CvdEvidence } from "./specialist-agents";
import { evaluateEvidence, type EvidenceAssessment } from "./evidence-evaluator";
import { computeAdaptiveFusion, type AdaptiveFusionResult, type SpecialistPerformance } from "./fusion-engine";

export interface SiloV19Input extends SiloInput {
  newsEvidence?: NewsEvidence[];
  onchainEvidence?: OnChainEvidence;
  orderflowEvidence?: OrderFlowEvidence;
  cvdEvidence?: CvdEvidence;
  specialistPerformance?: SpecialistPerformance[];
}
export interface SiloV19Result extends SiloResult {
  specialistAgents: AgentReport[];
  evidenceAssessment: EvidenceAssessment;
  adaptiveFusion: AdaptiveFusionResult;
}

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
    orderflow:input.orderflowEvidence,
    cvd:input.cvdEvidence
  });
  const evidenceAssessment=evaluateEvidence({now:input.now,symbol:input.symbol,agentReports:specialistAgents,
    orderflow:input.orderflowEvidence,onchain:input.onchainEvidence,news:input.newsEvidence,
    kronosGeneratedAt:input.kronos?.generatedAt});
  const adaptiveFusion=computeAdaptiveFusion(specialistAgents,input.specialistPerformance);
  let gated=applySpecialistSafetyGate(base,specialistAgents);
  const warnings=[...gated.warnings,...evidenceAssessment.warnings,...adaptiveFusion.warnings];
  if (gated.decision!=="NO_TRADE" && evidenceAssessment.passed &&
      adaptiveFusion.score>=70 && adaptiveFusion.direction!=="FLAT" &&
      adaptiveFusion.direction!==gated.decision) {
    gated={...gated,decision:"NO_TRADE",plan:undefined,
      warnings:[...warnings,"JEV evidence judge and adaptive fusion strongly contradict the base SILO direction; entry vetoed"]};
  } else gated={...gated,warnings};
  return {...gated,specialistAgents,evidenceAssessment,adaptiveFusion};
}
