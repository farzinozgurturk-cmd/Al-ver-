import type { Direction } from "./engine";
import type { AgentReport, NewsEvidence, OnChainEvidence, OrderFlowEvidence } from "./specialist-agents";

export interface EvidenceAssessment {
  engine: "JEV-evidence-judge";
  score: number;
  confidence: "low" | "moderate" | "high";
  passed: boolean;
  directionalAgreement: number;
  evidenceCount: number;
  reasons: string[];
  warnings: string[];
}

/** Deterministic evidence-quality judge inspired by JEV's role; not an LLM or price oracle. */
export function evaluateEvidence(input: {
  now: number; symbol: string; agentReports: AgentReport[];
  orderflow?: OrderFlowEvidence; onchain?: OnChainEvidence;
  news?: NewsEvidence[]; kronosGeneratedAt?: string;
}): EvidenceAssessment {
  const reasons: string[] = [], warnings: string[] = [];
  let score = 0, evidenceCount = 0;
  const fresh = (date: string | undefined, maxAge: number) => {
    const t = date ? Date.parse(date) : NaN;
    return Number.isFinite(t) && t <= input.now && input.now - t <= maxAge;
  };
  if (input.orderflow?.status === "available" && fresh(input.orderflow.observedAt, 120_000)) {
    score += 30; evidenceCount++; reasons.push("Order Flow تازه و قابل‌خواندن است");
  } else warnings.push("Order Flow تازه یا کامل در دسترس نیست");
  if (input.onchain?.status === "available" && fresh(input.onchain.observedAt, 15 * 60_000)) {
    score += 15; evidenceCount++; reasons.push("شواهد آن‌چین تازه است");
  }
  if (input.kronosGeneratedAt && fresh(input.kronosGeneratedAt, 5 * 60_000)) {
    score += 20; evidenceCount++; reasons.push("پیش‌بینی Kronos با زمان معتبر ثبت شده است");
  }
  const freshNews = (input.news ?? []).filter(n => Number.isFinite(n.publishedAt) &&
    n.publishedAt <= input.now && input.now - n.publishedAt <= 60 * 60_000 &&
    (!n.symbols?.length || n.symbols.some(s => s.toUpperCase() === input.symbol.toUpperCase())));
  if (freshNews.length) { score += 10; evidenceCount++; reasons.push("خبر مرتبط و تازه وجود دارد"); }
  const directional = input.agentReports.filter(a => a.agent !== "risk" && a.status === "active" && a.direction !== "FLAT");
  const longs = directional.filter(a => a.direction === "LONG").length;
  const shorts = directional.filter(a => a.direction === "SHORT").length;
  const agreement = directional.length ? Math.max(longs, shorts) / directional.length : 0;
  if (directional.length >= 3) { score += Math.round(25 * agreement); evidenceCount++; }
  if (agreement < 0.6 && directional.length >= 3) warnings.push("شواهد جهت‌دار با یکدیگر اختلاف دارند");
  score = Math.min(100, score);
  const confidence = score >= 75 ? "high" : score >= 50 ? "moderate" : "low";
  return { engine: "JEV-evidence-judge", score, confidence, passed: score >= 60 && evidenceCount >= 2,
    directionalAgreement: Math.round(agreement * 100), evidenceCount, reasons, warnings };
}
