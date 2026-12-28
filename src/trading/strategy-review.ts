/**
 * Al ver v1.9 — strategy candidate evaluator.
 * Ranks research candidates; never edits active parameters or risk limits.
 */
import type { StrategyMetrics } from "./learning";
export interface StrategyCandidate { strategyId:string; market:"forex"|"crypto"; metrics:StrategyMetrics; maxDrawdownR:number; validation:"in_sample"|"out_of_sample"|"paper"; }
export interface StrategyReview { strategyId:string; eligible:boolean; score:number; reasons:string[]; }
export function reviewStrategyCandidates(candidates:StrategyCandidate[], limits:{minimumTrades?:number; maxDrawdownR?:number}={}):StrategyReview[] {
  const minimum=Math.max(100,limits.minimumTrades??100), maxDd=limits.maxDrawdownR??10;
  return candidates.map(c=>{
    const reasons:string[]=[];
    if(c.metrics.strategyId!==c.strategyId||c.metrics.market!==c.market) reasons.push("شناسه راهبرد یا بازار با معیارها تطابق ندارد");
    if(c.metrics.evaluated<minimum) reasons.push("تعداد معاملات بسته‌شده به حداقل بررسی نرسیده است");
    if(!Number.isFinite(c.metrics.expectancyR)||c.metrics.expectancyR<=0) reasons.push("امید ریاضی خالص مثبت نیست");
    if(!Number.isFinite(c.maxDrawdownR)||c.maxDrawdownR>maxDd) reasons.push("افت سرمایه از حد مجاز بیشتر است");
    if(c.validation!=="paper"&&c.validation!=="out_of_sample") reasons.push("اعتبارسنجی خارج از نمونه یا paper trading کامل نیست");
    const eligible=reasons.length===0;
    const score=eligible?Math.max(0,Math.min(100,50+c.metrics.expectancyR*20-c.maxDrawdownR*2+c.metrics.winRate*20)):0;
    return {strategyId:c.strategyId,eligible,score,reasons};
  }).sort((a,b)=>b.score-a.score);
}
