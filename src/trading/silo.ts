/**
 * SILO — central decision brain for Al ver (v1.4 foundation).
 * Six specialist roles report to one coordinator: trend, momentum, volume,
 * volatility, external intelligence, and risk. No order execution.
 */
import type { Analysis, Candle, Direction, TradePlan, TimeframeSet } from "./engine";
import type { KronosForecastResponse } from "./kronos";

export type SiloDecision = "LONG" | "SHORT" | "NO_TRADE";
export type SpecialistRole = "trend" | "momentum" | "volume" | "volatility" | "external_intelligence" | "risk";

export interface SpecialistReport {
  role: SpecialistRole;
  direction: Direction;
  confidence: number; // heuristic score, not probability
  weight: number;
  veto: boolean;
  reasons: string[];
  warnings: string[];
  source: string;
}
export interface NormalizedExternalOpinion {
  provider: "chaingpt" | "other";
  scope?: "venue_timeframe" | "instrument_sentiment";
  symbol: string;
  venue: string;
  marketClass: "crypto" | "forex";
  marketType: "spot" | "perpetual" | "cfd";
  interval: string;
  direction: Direction;
  confidence: number;
  observedAt: string;
  validUntil: string;
  sourceId?: string;
}
export interface SiloConfig {
  minConsensusScore?: number;
  minDirectionalVotes?: number;
  maxExternalAgeMs?: number;
  maxExternalConfidence?: number;
  maxRiskPercent?: number;
  requireEngineAgreement?: boolean;
}
export interface SiloInput {
  symbol: string;
  venue: string;
  marketClass: "crypto" | "forex";
  marketType: "spot" | "perpetual" | "cfd";
  interval: string;
  now: number;
  candles: TimeframeSet;
  engine: Analysis;
  kronos?: KronosForecastResponse;
  externalOpinions?: NormalizedExternalOpinion[];
  config?: SiloConfig;
}
export interface SiloResult {
  decision: SiloDecision;
  score: number;
  confidence: number;
  reasons: string[];
  warnings: string[];
  specialists: SpecialistReport[];
  plan?: TradePlan;
  audit: {
    symbol: string; venue: string; marketClass: "crypto" | "forex"; marketType: "spot" | "perpetual" | "cfd"; interval: string;
    evaluatedAt: string; activeSpecialists: number; directionalVotes: number;
    longWeight: number; shortWeight: number; abstainWeight: number;
    engineDirection: Direction; kronosUsed: boolean; externalOpinionsUsed: number;
  };
}
const clamp = (n: number, min: number, max: number) => Math.min(max, Math.max(min, Number.isFinite(n) ? n : min));
function report(role: SpecialistRole, direction: Direction, confidence: number, weight: number,
  reasons: string[], warnings: string[] = [], source = "Al ver deterministic specialist", veto = false): SpecialistReport {
  return { role, direction, confidence: clamp(confidence, 0, 100), weight, veto, reasons, warnings, source };
}
function trendSpecialist(a: Analysis): SpecialistReport {
  const x = a.indicators;
  const h1 = x.h1.ema20 > x.h1.ema50 ? 1 : x.h1.ema20 < x.h1.ema50 ? -1 : 0;
  const h4 = x.h4.ema20 > x.h4.ema50 ? 1 : x.h4.ema20 < x.h4.ema50 ? -1 : 0;
  if (!h1 || h1 !== h4) return report("trend", "FLAT", 25, 1.4, [], ["روند ۱ساعته و ۴ساعته هم‌جهت نیست"]);
  return report("trend", h1 > 0 ? "LONG" : "SHORT", 90, 1.4, ["روند EMA در ۱ساعت و ۴ساعت هم‌جهت است"]);
}
function momentumSpecialist(a: Analysis): SpecialistReport {
  const rsi = a.indicators.m5.rsi14;
  const dir: Direction = rsi > 50 && rsi <= 68 ? "LONG" : rsi < 50 && rsi >= 32 ? "SHORT" : "FLAT";
  return report("momentum", dir, dir === "FLAT" ? 30 : 75, 1.1,
    dir === "FLAT" ? [] : ["RSI تایم‌فریم ۵دقیقه مومنتوم را تأیید می‌کند"],
    dir === "FLAT" ? ["RSI خارج از محدوده تأیید مومنتوم است"] : []);
}
function volumeSpecialist(c: Candle[]): SpecialistReport {
  if (c.length < 21) return report("volume", "FLAT", 0, 0.8, [], ["داده حجم کافی نیست"]);
  const avg = c.slice(-21, -1).reduce((s, x) => s + x.volume, 0) / 20;
  const last = c[c.length - 1];
  if (avg <= 0 || last.volume < avg * 1.2) return report("volume", "FLAT", 20, 0.8, [], ["حجم حداقل ۲۰٪ بالاتر از میانگین ۲۰ کندل نیست"]);
  const direction: Direction = last.close > last.open ? "LONG" : last.close < last.open ? "SHORT" : "FLAT";
  return report("volume", direction, direction === "FLAT" ? 20 : 70, 0.8,
    direction === "FLAT" ? [] : ["حجم بالا با جهت کندل جاری همراه است"]);
}
function volatilitySpecialist(a: Analysis, last: Candle): SpecialistReport {
  const ratio = a.indicators.m5.atr14 / last.close;
  if (!Number.isFinite(ratio) || ratio <= 0 || ratio > 0.02) return report("volatility", "FLAT", 15, 0.8, [], ["نوسان برای ورود طبق آستانه فعلی نامناسب است"]);
  const direction: Direction = a.indicators.m5.ema9 > a.indicators.m5.ema21 ? "LONG" :
    a.indicators.m5.ema9 < a.indicators.m5.ema21 ? "SHORT" : "FLAT";
  return report("volatility", direction, direction === "FLAT" ? 20 : 65, 0.8,
    direction === "FLAT" ? [] : ["ATR نسبت به قیمت در محدوده مجاز و EMAها جهت‌دارند"]);
}
function lastCandleTimeForInterval(input: SiloInput): number | undefined {
  const interval = input.interval.toLowerCase();
  if (["5m", "5min", "5"].includes(interval)) return input.candles.m5[input.candles.m5.length - 1]?.time;
  if (["1h", "60m", "60min"].includes(interval)) return input.candles.h1[input.candles.h1.length - 1]?.time;
  if (["4h", "240m", "240min"].includes(interval)) return input.candles.h4[input.candles.h4.length - 1]?.time;
  return undefined;
}
function externalSpecialist(input: SiloInput, maxAgeMs: number, maxConfidence: number): SpecialistReport {
  const opinions: Array<{ direction: Direction; confidence: number; source: string }> = [];
  if (input.kronos) {
    const k = input.kronos;
    const identity = k.symbol === input.symbol && k.venue === input.venue && k.marketClass === input.marketClass && k.marketType === input.marketType && k.interval === input.interval;
    const generated = Date.parse(k.generatedAt);
    const lastInput = lastCandleTimeForInterval(input);
    const first = k.forecast[0]?.close, last = k.forecast[k.forecast.length - 1]?.close;
    if (identity && Number.isFinite(generated) && input.now >= generated && input.now - generated <= maxAgeMs &&
        Number.isFinite(lastInput) && k.inputLastCandleTime === lastInput && Number.isFinite(first) && Number.isFinite(last) && first > 0) {
      const change = (last - first) / first;
      opinions.push({ direction: Math.abs(change) < 0.001 ? "FLAT" : change > 0 ? "LONG" : "SHORT",
        confidence: clamp(Math.abs(change) * 5000, 20, maxConfidence), source: "Kronos forecast" });
    }
  }
  for (const o of input.externalOpinions ?? []) {
    const observed = Date.parse(o.observedAt), expires = Date.parse(o.validUntil);
    const instrumentSentiment = o.provider === "chaingpt" && o.scope === "instrument_sentiment";
    const matches = o.symbol.toUpperCase() === input.symbol.toUpperCase() && o.marketClass === input.marketClass &&
      (instrumentSentiment ? input.marketClass === "crypto" : o.venue === input.venue && o.marketType === input.marketType && o.interval === input.interval);
    if (matches && Number.isFinite(observed) && Number.isFinite(expires) && input.now >= observed &&
        input.now <= expires && input.now - observed <= maxAgeMs) {
      opinions.push({ direction: o.direction, confidence: clamp(o.confidence, 0, o.provider === "chaingpt" ? Math.min(maxConfidence, 55) : maxConfidence),
        source: o.provider + (o.sourceId ? ":" + o.sourceId : "") });
    }
  }
  if (!opinions.length) return report("external_intelligence", "FLAT", 0, 1, [], ["پیش‌بینی معتبر و به‌روز Kronos یا نظر خارجی معتبر در دسترس نیست"]);
  const longs = opinions.filter(x => x.direction === "LONG"), shorts = opinions.filter(x => x.direction === "SHORT");
  const chosen: Direction = longs.length === shorts.length ? "FLAT" : longs.length > shorts.length ? "LONG" : "SHORT";
  const supporters = chosen === "LONG" ? longs : chosen === "SHORT" ? shorts : [];
  const confidence = supporters.length ? supporters.reduce((s, x) => s + x.confidence, 0) / supporters.length : 20;
  return report("external_intelligence", chosen, confidence, 1,
    supporters.map(x => x.source + " از جهت " + x.direction + " پشتیبانی می‌کند"),
    longs.length && shorts.length ? ["تحلیل‌گرهای خارجی با یکدیگر اختلاف دارند"] : [], opinions.map(x => x.source).join(", "));
}
function riskSpecialist(a: Analysis): SpecialistReport {
  const p = a.plan;
  if (!p || a.direction === "FLAT") return report("risk", "FLAT", 0, 0, [], ["موتور پایه برنامه ورود معتبر نداده است"], "Risk guardian", true);
  const valid = [p.entry, p.stopLoss, p.riskAmount, p.riskPerUnit, p.positionUnits, ...p.targets].every(Number.isFinite) &&
    p.entry > 0 && p.stopLoss > 0 && p.riskAmount > 0 && p.riskPerUnit > 0 && p.positionUnits > 0 &&
    (p.direction === "LONG" ? p.stopLoss < p.entry && p.targets.every(t => t > p.entry) :
      p.stopLoss > p.entry && p.targets.every(t => t < p.entry));
  if (!valid) return report("risk", "FLAT", 0, 0, [], ["ساختار حدضرر یا اهداف نامعتبر است"], "Risk guardian", true);
  return report("risk", p.direction, 85, 1.2, ["ساختار ورود، حدضرر و اهداف از نظر جهت معتبر است"],
    ["کنترل درصد ریسک حساب و مشخصات قرارداد باید در لایه مستقل اجرا شود"], "Risk guardian");
}
export function coordinateSilo(input: SiloInput): SiloResult {
  if (!input.symbol.trim() || !input.venue.trim() || !input.interval.trim() || !Number.isFinite(input.now) || input.now <= 0)
    throw new Error("SILO requires symbol, venue, interval and a valid timestamp");
  const last = input.candles.m5[input.candles.m5.length - 1];
  if (!last || !Number.isFinite(last.time) || input.now < last.time) throw new Error("SILO received invalid or future candle data");
  const cfg = input.config ?? {};
  const minScore = clamp(cfg.minConsensusScore ?? 70, 50, 95);
  const minVotes = Math.max(2, Math.floor(cfg.minDirectionalVotes ?? 3));
  const maxAge = Math.max(10000, cfg.maxExternalAgeMs ?? 300000);
  const maxExternalConfidence = clamp(cfg.maxExternalConfidence ?? 85, 0, 85);
  const specialists = [trendSpecialist(input.engine), momentumSpecialist(input.engine),
    volumeSpecialist(input.candles.m5), volatilitySpecialist(input.engine, last),
    externalSpecialist(input, maxAge, maxExternalConfidence), riskSpecialist(input.engine)];
  const risk = specialists.find(x => x.role === "risk")!;
  const directional = specialists.filter(x => x.role !== "risk" && x.direction !== "FLAT");
  const longWeight = directional.filter(x => x.direction === "LONG").reduce((s, x) => s + x.weight * x.confidence / 100, 0);
  const shortWeight = directional.filter(x => x.direction === "SHORT").reduce((s, x) => s + x.weight * x.confidence / 100, 0);
  const abstainWeight = specialists.filter(x => x.role !== "risk" && x.direction === "FLAT").reduce((s, x) => s + x.weight, 0);
  const winner: Direction = longWeight === shortWeight ? "FLAT" : longWeight > shortWeight ? "LONG" : "SHORT";
  const winners = directional.filter(x => x.direction === winner), losers = directional.filter(x => x.direction !== winner);
  const total = longWeight + shortWeight;
  const consensus = total > 0 ? Math.max(longWeight, shortWeight) / total * 100 : 0;
  const score = Math.round(consensus * Math.min(1, winners.length / minVotes));
  const warnings = specialists.flatMap(x => x.warnings), reasons = specialists.flatMap(x => x.reasons);
  if (losers.length) warnings.push("بین برخی تحلیل‌گرهای تخصصی اختلاف جهت وجود دارد");
  if (input.engine.direction !== winner) warnings.push("جهت موتور پایه با اجماع SILO یکسان نیست");
  if (input.engine.direction === "FLAT") warnings.push("موتور پایه ورود را تأیید نکرده است");
  if (risk.veto) warnings.push("مدیر ریسک ورود را مسدود کرده است");
  const requireEngineAgreement = cfg.requireEngineAgreement !== false;
  const eligible = winner !== "FLAT" && winners.length >= minVotes && score >= minScore && !risk.veto &&
    (!requireEngineAgreement || input.engine.direction === winner) && risk.direction === winner;
  const decision: SiloDecision = eligible ? winner : "NO_TRADE";
  if (!eligible) warnings.push("اجماع و کنترل‌های ایمنی کامل نیست؛ تصمیم نهایی NO_TRADE است");
  return {
    decision, score, confidence: Math.round(clamp(score * risk.confidence / 100, 0, 100)),
    reasons, warnings, specialists, plan: decision === "NO_TRADE" ? undefined : input.engine.plan,
    audit: { symbol: input.symbol, venue: input.venue, marketClass: input.marketClass, marketType: input.marketType, interval: input.interval,
      evaluatedAt: new Date(input.now).toISOString(),
      activeSpecialists: specialists.filter(x => x.role === "risk" || x.confidence > 0).length,
      directionalVotes: directional.length, longWeight, shortWeight, abstainWeight,
      engineDirection: input.engine.direction, kronosUsed: !!input.kronos,
      externalOpinionsUsed: (input.externalOpinions ?? []).length }
  };
}
