/**
 * Al ver v1.9 — independently callable SILO specialist agents.
 * These agents produce auditable research reports; only the risk veto can
 * further restrict a core SILO decision. They never submit orders.
 */
import type { Analysis, Candle, Direction, TimeframeSet } from "./engine";

export type SpecialistAgentId = "trend" | "momentum" | "volume" | "volatility" | "fvg" | "gold" | "news" | "risk" | "onchain" | "orderflow" | "cvd";
export interface AgentReport {
  agent: SpecialistAgentId;
  status: "active" | "not_applicable" | "insufficient_data";
  direction: Direction;
  score: number;
  veto: boolean;
  reasons: string[];
  warnings: string[];
  evaluatedAt: number;
}
export interface NewsEvidence {
  id: string;
  publishedAt: number;
  impact: "low" | "medium" | "high";
  direction: Direction;
  symbols?: string[];
  source: string;
}
export interface OnChainEvidence {
  provider: string;
  observedAt: string;
  status: "available" | "unavailable";
  mempool?: { transactionCount: number; virtualSize: number; totalFeesBtc: number; feeHistogramBuckets: number } | null;
  recommendedFeesSatVb?: { fastest: number; halfHour: number; hour: number; economy: number } | null;
  tipHeight?: number | null;
  recentBlocks?: Array<{ height: number; timestamp: number; transactionCount: number; sizeBytes: number; medianFeeSatVb?: number; averageFeeSatVb?: number }>;
  averageRecentBlockIntervalSeconds?: number | null;
  limitations?: string[];
  warnings?: string[];
}

export interface OrderFlowEvidence {
  provider: string; observedAt: string; status: "available" | "partial" | "unavailable";
  cvd?: { windowTrades: number; takerBuyQuote: number; takerSellQuote: number; deltaQuote: number; deltaPercent: number } | null;
  orderBook?: { bidNotional: number; askNotional: number; imbalancePercent: number; levels: number } | null;
  funding?: { rate: number; fundingTime: number } | null;
  openInterest?: { contracts: number; time: number } | null;
  liquidations?: { buySideNotional: number; sellSideNotional: number; records: number } | null;
  limitations?: string[]; warnings?: string[];
}

export interface CvdEvidence {
  provider: string;
  symbol: string;
  marketType: "spot" | "perpetual";
  status: "available" | "unavailable";
  windowTrades: number;
  takerBuyQuote: number;
  takerSellQuote: number;
  deltaQuote: number;
  deltaPercent: number;
  signal: "BUY_PRESSURE" | "SELL_PRESSURE" | "BALANCED";
  observedAt: string;
  limitations?: string[];
}

export interface SpecialistAgentInput {
  symbol: string;
  marketClass: "forex" | "crypto";
  now: number;
  candles: TimeframeSet;
  analysis: Analysis;
  news?: NewsEvidence[];
  onchain?: OnChainEvidence;
  orderflow?: OrderFlowEvidence;
  cvd?: CvdEvidence;
}

const report = (agent: SpecialistAgentId, now: number, direction: Direction, score: number,
  reasons: string[] = [], warnings: string[] = [], status: AgentReport["status"] = "active",
  veto = false): AgentReport => ({ agent, status, direction, score, veto, reasons, warnings, evaluatedAt: now });

function trendAgent(i: SpecialistAgentInput): AgentReport {
  const { h1, h4 } = i.analysis.indicators;
  const a = Math.sign(h1.ema20 - h1.ema50), b = Math.sign(h4.ema20 - h4.ema50);
  if (!a || a !== b) return report("trend", i.now, "FLAT", 20, [], ["تأیید روند ۱ساعته و ۴ساعته هم‌جهت نیست"]);
  return report("trend", i.now, a > 0 ? "LONG" : "SHORT", 85, ["EMAهای ۲۰/۵۰ در ۱ساعت و ۴ساعت هم‌جهت‌اند"]);
}
function momentumAgent(i: SpecialistAgentInput): AgentReport {
  const r = i.analysis.indicators.m5.rsi14;
  const d: Direction = r >= 52 && r <= 68 ? "LONG" : r <= 48 && r >= 32 ? "SHORT" : "FLAT";
  return report("momentum", i.now, d, d === "FLAT" ? 25 : 75,
    d === "FLAT" ? [] : ["RSI پنج‌دقیقه‌ای مومنتوم را تأیید می‌کند"],
    d === "FLAT" ? ["مومنتوم در محدوده تأیید نیست"] : []);
}
function volumeAgent(i: SpecialistAgentInput): AgentReport {
  const c = i.candles.m5;
  if (c.length < 21) return report("volume", i.now, "FLAT", 0, [], ["حداقل ۲۱ کندل برای سنجش حجم لازم است"], "insufficient_data");
  const avg = c.slice(-21, -1).reduce((s, x) => s + x.volume, 0) / 20;
  const last = c[c.length - 1];
  if (avg <= 0 || last.volume < avg * 1.2) return report("volume", i.now, "FLAT", 20, [], ["حجم ۲۰٪ بالاتر از میانگین نیست"]);
  const d: Direction = last.close > last.open ? "LONG" : last.close < last.open ? "SHORT" : "FLAT";
  return report("volume", i.now, d, d === "FLAT" ? 20 : 70, d === "FLAT" ? [] : ["حجم و جهت کندل همسو هستند"]);
}
function volatilityAgent(i: SpecialistAgentInput): AgentReport {
  const last = i.candles.m5[i.candles.m5.length - 1];
  const atr = i.analysis.indicators.m5.atr14;
  const ratio = atr / last.close;
  if (!Number.isFinite(ratio) || ratio <= 0 || ratio > 0.02) return report("volatility", i.now, "FLAT", 10, [], ["نوسان خارج از آستانه مجاز این عامل است"]);
  const d: Direction = i.analysis.indicators.m5.ema9 > i.analysis.indicators.m5.ema21 ? "LONG" :
    i.analysis.indicators.m5.ema9 < i.analysis.indicators.m5.ema21 ? "SHORT" : "FLAT";
  return report("volatility", i.now, d, d === "FLAT" ? 20 : 65, d === "FLAT" ? [] : ["ATR و EMA شرایط حرکتی را تأیید می‌کنند"]);
}
function fvgAgent(i: SpecialistAgentInput): AgentReport {
  const c = i.candles.m5;
  if (c.length < 3) return report("fvg", i.now, "FLAT", 0, [], ["برای FVG سه کندل لازم است"], "insufficient_data");
  const a = c[c.length - 3], b = c[c.length - 2], z = c[c.length - 1];
  const bullishGap = z.low > a.high;
  const bearishGap = z.high < a.low;
  if (bullishGap) return report("fvg", i.now, "LONG", 75, ["FVG صعودی سه‌کندلی شناسایی شد: " + a.high + " تا " + z.low]);
  if (bearishGap) return report("fvg", i.now, "SHORT", 75, ["FVG نزولی سه‌کندلی شناسایی شد: " + z.high + " تا " + a.low]);
  return report("fvg", i.now, "FLAT", 15, [], ["در سه کندل اخیر شکاف FVG معتبر دیده نشد"]);
}
function goldAgent(i: SpecialistAgentInput): AgentReport {
  const s = i.symbol.toUpperCase();
  if (i.marketClass !== "forex" || !(s.includes("XAU") || s.includes("GOLD")))
    return report("gold", i.now, "FLAT", 0, [], [], "not_applicable");
  const h1 = i.analysis.indicators.h1, h4 = i.analysis.indicators.h4;
  const d1 = Math.sign(h1.ema20 - h1.ema50), d4 = Math.sign(h4.ema20 - h4.ema50);
  const atrRatio = i.analysis.indicators.m5.atr14 / i.candles.m5[i.candles.m5.length - 1].close;
  if (!d1 || d1 !== d4) return report("gold", i.now, "FLAT", 20, [], ["روند طلا در تایم‌فریم‌های بالاتر هم‌جهت نیست"]);
  if (!Number.isFinite(atrRatio) || atrRatio > 0.015) return report("gold", i.now, "FLAT", 15, [], ["نوسان طلا از آستانه محافظه‌کارانه عبور کرده است"]);
  return report("gold", i.now, d1 > 0 ? "LONG" : "SHORT", 80, ["عامل تخصصی طلا: روند ۱ساعت/۴ساعت و نوسان بررسی شد"]);
}
function newsAgent(i: SpecialistAgentInput): AgentReport {
  const fresh = (i.news ?? []).filter(n => Number.isFinite(n.publishedAt) && n.publishedAt <= i.now &&
    i.now - n.publishedAt <= 60 * 60_000 && (n.symbols?.length ? n.symbols.some(s => s.toUpperCase() === i.symbol.toUpperCase()) : true));
  if (!fresh.length) return report("news", i.now, "FLAT", 0, [], ["خبر مرتبط و تازه‌ای به عامل خبری داده نشده است"], "insufficient_data");
  const weight = (n: NewsEvidence) => n.impact === "high" ? 3 : n.impact === "medium" ? 2 : 1;
  const score = fresh.reduce((s, n) => s + (n.direction === "LONG" ? weight(n) : n.direction === "SHORT" ? -weight(n) : 0), 0);
  const d: Direction = score > 0 ? "LONG" : score < 0 ? "SHORT" : "FLAT";
  return report("news", i.now, d, Math.min(80, 40 + Math.abs(score) * 5),
    ["عامل خبر: " + fresh.length + " خبر تازه از منبع داده‌شده بررسی شد"],
    d === "FLAT" ? ["اخبار خنثی یا متعارض‌اند"] : []);
}
function riskAgent(i: SpecialistAgentInput): AgentReport {
  const p = i.analysis.plan;
  if (!p || i.analysis.direction === "FLAT") return report("risk", i.now, "FLAT", 0, [], ["برنامه ورود معتبر وجود ندارد"], "active", true);
  const valid = [p.entry, p.stopLoss, p.riskAmount, p.riskPerUnit, p.positionUnits, ...p.targets].every(Number.isFinite) &&
    p.entry > 0 && p.stopLoss > 0 && p.riskAmount > 0 && p.riskPerUnit > 0 && p.positionUnits > 0 &&
    (p.direction === "LONG" ? p.stopLoss < p.entry && p.targets.every(t => t > p.entry) :
      p.stopLoss > p.entry && p.targets.every(t => t < p.entry));
  return valid
    ? report("risk", i.now, p.direction, 85, ["ساختار حدضرر و اهداف از نظر هندسی معتبر است"],
      ["اندازه واقعی معامله باید با مشخصات قرارداد و حساب محاسبه شود"])
    : report("risk", i.now, "FLAT", 0, [], ["برنامه ریسک نامعتبر است"], "active", true);
}

function orderflowAgent(i: SpecialistAgentInput): AgentReport {
  const d=i.orderflow;
  if (!d || d.status==="unavailable" || !d.cvd || !d.orderBook)
    return report("orderflow",i.now,"FLAT",0,[],d?.warnings ?? ["CVD و عمق سفارشات هم‌زمان در دسترس نیستند"],"insufficient_data");
  const cvd=d.cvd.deltaPercent, book=d.orderBook.imbalancePercent;
  const aligned=(cvd>=8 && book>=12) || (cvd<=-8 && book<=-12);
  const direction:Direction=aligned?(cvd>0?"LONG":"SHORT"):"FLAT";
  const reasons=[`CVD در ${d.cvd.windowTrades} معامله تجمیعی: ${cvd.toFixed(2)}٪`,
    `عدم‌تعادل دفتر سفارش: ${book.toFixed(2)}٪`];
  if(d.funding) reasons.push(`Funding: ${d.funding.rate}`);
  if(d.openInterest) reasons.push(`Open Interest: ${d.openInterest.contracts}`);
  if(d.liquidations) reasons.push(`نمونه لیکوییدیشن: ${d.liquidations.records} رکورد`);
  return report("orderflow",i.now,direction,aligned?75:30,reasons,
    [...(aligned?[]:["CVD و عدم‌تعادل دفتر سفارش هم‌جهت و قوی نیستند؛ عامل بدون رأی ماند"]),...(d.limitations??[]),...(d.warnings??[])],
    d.status==="available"?"active":"insufficient_data");
}

function onchainAgent(i: SpecialistAgentInput): AgentReport {
  const d = i.onchain;
  if (!d || d.status !== "available" || !d.mempool || !d.recommendedFeesSatVb)
    return report("onchain", i.now, "FLAT", 0, [], d?.warnings ?? ["داده معتبر آن‌چین در دسترس نیست؛ عامل بدون رأی باقی ماند"], "insufficient_data");
  const tx = d.mempool.transactionCount, vsize = d.mempool.virtualSize;
  const fees = d.recommendedFeesSatVb;
  const congestion = fees.fastest >= 30 || tx >= 100000 ? "high" : fees.fastest <= 5 && tx < 30000 ? "low" : "moderate";
  const reasons = [
    `شبکه بیت‌کوین: ${tx.toLocaleString("en-US")} تراکنش در ممپول؛ حجم مجازی ${vsize.toLocaleString("en-US")} vB`,
    `کارمزد پیشنهادی sat/vB: فوری ${fees.fastest}، نیم‌ساعت ${fees.halfHour}، اقتصادی ${fees.economy}`,
    `میانگین تراکنش ۶ بلوک اخیر: ${d.recentBlocks?.length ? Math.round(d.recentBlocks.reduce((s,b)=>s+b.transactionCount,0)/d.recentBlocks.length) : "نامشخص"}`
  ];
  return report("onchain", i.now, "FLAT", congestion === "high" ? 70 : congestion === "low" ? 45 : 55,
    ["منبع: " + d.provider, ...reasons],
    ["فعالیت و ازدحام شبکه به‌تنهایی جهت قیمت را مشخص نمی‌کند؛ این عامل رأی LONG/SHORT نمی‌دهد", ...(d.limitations ?? [])], "active");
}

function cvdAgent(i: SpecialistAgentInput): AgentReport {
  const d = i.cvd;
  if (!d || d.status !== "available" || !Number.isFinite(d.deltaPercent) || d.windowTrades <= 0)
    return report("cvd", i.now, "FLAT", 0, [], ["داده CVD معتبر از معاملات خام Binance موجود نیست"], "insufficient_data");
  const direction: Direction = d.signal === "BUY_PRESSURE" ? "LONG" : d.signal === "SELL_PRESSURE" ? "SHORT" : "FLAT";
  const score = direction === "FLAT" ? 30 : Math.min(80, 55 + Math.abs(d.deltaPercent));
  return report("cvd", i.now, direction, score, [
    `CVD رولینگ ${d.windowTrades} معامله: دلتا ${d.deltaQuote.toFixed(2)} ${d.symbol} quote؛ ${d.deltaPercent.toFixed(2)}٪`,
    `فشار ${d.signal === "BUY_PRESSURE" ? "خرید تهاجمی" : d.signal === "SELL_PRESSURE" ? "فروش تهاجمی" : "متعادل"} در Binance ${d.marketType}`,
    "منبع: " + d.provider
  ], ["CVD فقط شواهد جریان سفارش است و به‌تنهایی مجوز ورود نیست", ...(d.limitations ?? [])]);
}

/** Runs every applicable specialist for each evaluation and returns an audit trail. */
export function runSpecialistAgents(input: SpecialistAgentInput): AgentReport[] {
  if (!input.symbol.trim() || !Number.isFinite(input.now) || input.now <= 0) throw new Error("Valid symbol and timestamp are required");
  if (!input.candles.m5.length) throw new Error("Specialist agents require market candles");
  return [trendAgent(input), momentumAgent(input), volumeAgent(input), volatilityAgent(input),
    fvgAgent(input), goldAgent(input), newsAgent(input), riskAgent(input), onchainAgent(input), orderflowAgent(input), cvdAgent(input)];
}

/** Apply specialist risk vetoes without allowing research agents to force a trade. */
export function applySpecialistSafetyGate<T extends { decision: "LONG" | "SHORT" | "NO_TRADE"; warnings: string[] }>(
  core: T, agents: AgentReport[]
): T {
  const veto = agents.some(a => a.agent === "risk" && a.veto);
  if (!veto || core.decision === "NO_TRADE") return core;
  return { ...core, decision: "NO_TRADE", warnings: [...core.warnings, "عامل تخصصی Risk ورود را مسدود کرد"] };
}
