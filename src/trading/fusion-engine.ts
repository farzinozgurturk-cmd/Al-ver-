import type { Direction } from "./engine";
import type { AgentReport } from "./specialist-agents";

export interface SpecialistPerformance { agent: string; samples: number; correct: number; }
export interface AdaptiveFusionResult {
  direction: Direction; score: number; longWeight: number; shortWeight: number;
  weights: Record<string, number>; calibratedAgents: string[]; warnings: string[];
}
const BASE: Record<string, number> = {
  trend: 1.2, momentum: 1, volume: 0.9, volatility: 0.8, fvg: 0.8,
  gold: 0.9, news: 0.7, onchain: 0.35, orderflow: 1.15, risk: 0
};
const clamp = (n:number,lo:number,hi:number)=>Math.min(hi,Math.max(lo,n));

/** Weights only adapt after 30 resolved outcomes; Laplace smoothing limits overfit. */
export function computeAdaptiveFusion(reports: AgentReport[], history: SpecialistPerformance[] = []): AdaptiveFusionResult {
  const weights: Record<string,number> = {}, calibratedAgents:string[] = [], warnings:string[] = [];
  for (const [agent,base] of Object.entries(BASE)) {
    const h=history.find(x=>x.agent===agent);
    let factor=1;
    if (h && Number.isInteger(h.samples) && h.samples>=30 && h.correct>=0 && h.correct<=h.samples) {
      const accuracy=(h.correct+10)/(h.samples+20);
      factor=clamp(accuracy/0.5,0.75,1.25);
      calibratedAgents.push(agent);
    } else if (h && h.samples>0) warnings.push(agent+": داده پیامد کمتر از ۳۰ نمونه؛ وزن پایه حفظ شد");
    weights[agent]=Number((base*factor).toFixed(4));
  }
  let longWeight=0,shortWeight=0;
  for (const r of reports) {
    if (r.status!=="active" || r.agent==="risk" || r.direction==="FLAT") continue;
    const contribution=(weights[r.agent] ?? 0.5)*clamp(r.score,0,100)/100;
    if(r.direction==="LONG") longWeight+=contribution; else shortWeight+=contribution;
  }
  const total=longWeight+shortWeight;
  const direction:Direction=longWeight===shortWeight?"FLAT":longWeight>shortWeight?"LONG":"SHORT";
  const score=total?Math.round(Math.max(longWeight,shortWeight)/total*100):0;
  if(!calibratedAgents.length) warnings.push("وزن‌دهی تطبیقی تا ورود حداقل ۳۰ نتیجه برچسب‌خورده برای هر متخصص، با وزن پایه کار می‌کند");
  return {direction,score,longWeight:Number(longWeight.toFixed(4)),shortWeight:Number(shortWeight.toFixed(4)),weights,calibratedAgents,warnings};
}

/** Update counters only after a forecast horizon has closed and the actual direction is known. */
export function recordSpecialistOutcome(history: SpecialistPerformance[], reports: AgentReport[], actual: Direction): SpecialistPerformance[] {
  return reports.filter(r=>r.status==="active" && r.agent!=="risk" && r.direction!=="FLAT").map(r=>{
    const old=history.find(h=>h.agent===r.agent) ?? {agent:r.agent,samples:0,correct:0};
    return {...old,samples:old.samples+1,correct:old.correct+(r.direction===actual?1:0)};
  }).reduce((all,next)=>{const i=all.findIndex(x=>x.agent===next.agent);if(i<0)all.push(next);else all[i]=next;return all;},history.map(x=>({...x})));
}
