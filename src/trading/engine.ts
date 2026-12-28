/**
 * Al ver Trading Engine — v1.1
 * Deterministic, explainable signal engine. It does NOT place orders.
 * Candle arrays must be chronological (oldest first) and use one consistent
 * price unit per instrument. Feed this module with verified market data.
 */

export type Direction = "LONG" | "SHORT" | "FLAT";
export interface Candle {
  time: number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}
export interface TimeframeSet {
  m5: Candle[];
  h1: Candle[];
  h4: Candle[];
}
export interface EngineConfig {
  accountEquity: number;
  riskPercent?: number; // hard-capped at 1% per trade
  minScore?: number;    // default 70/100
}
export interface TradePlan {
  direction: "LONG" | "SHORT";
  entry: number;
  stopLoss: number;
  targets: number[];
  riskAmount: number;
  riskPerUnit: number;
  positionUnits: number;
  rewardRisk: number[];
}
export interface Analysis {
  direction: Direction;
  score: number;
  reasons: string[];
  warnings: string[];
  plan?: TradePlan;
  indicators: {
    m5: { ema9: number; ema21: number; rsi14: number; atr14: number };
    h1: { ema20: number; ema50: number; rsi14: number };
    h4: { ema20: number; ema50: number; rsi14: number };
  };
}

const finite = (n: number) => Number.isFinite(n);
function validateCandles(c: Candle[], label: string, minimum = 55): void {
  if (!Array.isArray(c) || c.length < minimum) {
    throw new Error(label + " requires at least " + minimum + " candles");
  }
  for (let i = 0; i < c.length; i++) {
    const x = c[i];
    if (![x.time, x.open, x.high, x.low, x.close, x.volume].every(finite) ||
        x.high < x.low || x.close <= 0 || x.open <= 0 || x.volume < 0 ||
        (i > 0 && x.time <= c[i - 1].time)) {
      throw new Error(label + " contains invalid or unordered candles");
    }
  }
}

export function ema(values: number[], period: number): number {
  if (period < 2 || values.length < period) throw new Error("Insufficient EMA data");
  const k = 2 / (period + 1);
  let value = values.slice(0, period).reduce((a, b) => a + b, 0) / period;
  for (let i = period; i < values.length; i++) value = values[i] * k + value * (1 - k);
  return value;
}

export function rsi(values: number[], period = 14): number {
  if (values.length < period + 1) throw new Error("Insufficient RSI data");
  let gains = 0, losses = 0;
  for (let i = 1; i <= period; i++) {
    const d = values[i] - values[i - 1];
    if (d > 0) gains += d; else losses -= d;
  }
  let avgGain = gains / period, avgLoss = losses / period;
  for (let i = period + 1; i < values.length; i++) {
    const d = values[i] - values[i - 1];
    avgGain = (avgGain * (period - 1) + Math.max(d, 0)) / period;
    avgLoss = (avgLoss * (period - 1) + Math.max(-d, 0)) / period;
  }
  if (avgLoss === 0) return 100;
  return 100 - 100 / (1 + avgGain / avgLoss);
}

export function atr(candles: Candle[], period = 14): number {
  if (candles.length < period + 1) throw new Error("Insufficient ATR data");
  const ranges: number[] = [];
  for (let i = 1; i < candles.length; i++) {
    const c = candles[i], prev = candles[i - 1];
    ranges.push(Math.max(c.high - c.low, Math.abs(c.high - prev.close), Math.abs(c.low - prev.close)));
  }
  let value = ranges.slice(0, period).reduce((a, b) => a + b, 0) / period;
  for (let i = period; i < ranges.length; i++) value = (value * (period - 1) + ranges[i]) / period;
  return value;
}

function closes(c: Candle[]) { return c.map(x => x.close); }
function trend(c: Candle[]) {
  const v = closes(c);
  const e20 = ema(v, 20), e50 = ema(v, 50), r = rsi(v);
  return { ema20: e20, ema50: e50, rsi14: r, bias: e20 > e50 && v[v.length - 1] > e20 ? 1 :
    e20 < e50 && v[v.length - 1] < e20 ? -1 : 0 };
}

export function analyzeMarket(data: TimeframeSet, config: EngineConfig): Analysis {
  validateCandles(data.m5, "5m");
  validateCandles(data.h1, "1h");
  validateCandles(data.h4, "4h");
  if (!finite(config.accountEquity) || config.accountEquity <= 0) throw new Error("accountEquity must be positive");

  const c5 = data.m5, v5 = closes(c5), last = c5[c5.length - 1];
  const e9 = ema(v5, 9), e21 = ema(v5, 21), r5 = rsi(v5), a5 = atr(c5);
  const h1 = trend(data.h1), h4 = trend(data.h4);
  const reasons: string[] = [], warnings: string[] = [];
  let direction: Direction = "FLAT", score = 0;

  if (h4.bias !== 0 && h4.bias === h1.bias) {
    score += 35;
    reasons.push("۱ساعته و ۴ساعته هم‌جهت هستند");
  } else {
    warnings.push("تأیید روند در تایم‌فریم‌های بالاتر وجود ندارد");
  }
  const aligned = h1.bias !== 0 && h1.bias === h4.bias;
  const trigger = e9 > e21 ? 1 : e9 < e21 ? -1 : 0;
  if (aligned && trigger === h1.bias) {
    score += 25;
    reasons.push("EMA 9/21 در ۵دقیقه با روند بالاتر هم‌جهت است");
  }
  if (aligned && ((h1.bias === 1 && r5 >= 50 && r5 <= 68) ||
                  (h1.bias === -1 && r5 <= 50 && r5 >= 32))) {
    score += 20;
    reasons.push("RSI در محدوده مومنتوم قابل‌قبول است");
  } else {
    warnings.push("RSI تأیید کامل مومنتوم نمی‌دهد");
  }
  const avgVol = c5.slice(-21, -1).reduce((s, x) => s + x.volume, 0) / 20;
  if (avgVol > 0 && last.volume >= avgVol * 1.2) {
    score += 10;
    reasons.push("حجم حداقل ۲۰٪ بالاتر از میانگین ۲۰ کندل است");
  } else {
    warnings.push("افزایش حجم تأیید نشده است");
  }
  if (a5 > 0 && a5 / last.close < 0.02) {
    score += 10;
    reasons.push("نوسان فعلی نسبت به قیمت در محدوده قابل‌قبول است");
  } else {
    warnings.push("نوسان غیرعادی یا بسیار بالا است");
  }

  const minScore = Math.min(100, Math.max(50, config.minScore ?? 70));
  if (aligned && trigger === h1.bias && score >= minScore) direction = h1.bias === 1 ? "LONG" : "SHORT";
  else warnings.push("شرایط ورود کامل نیست؛ فعلاً معامله نکن");

  let plan: TradePlan | undefined;
  if (direction !== "FLAT") {
    const riskPercent = Math.min(1, Math.max(0.1, config.riskPercent ?? 0.5));
    const riskAmount = config.accountEquity * riskPercent / 100;
    const entry = last.close;
    const riskPerUnit = a5 * 1.5;
    const stopLoss = direction === "LONG" ? entry - riskPerUnit : entry + riskPerUnit;
    const targets = [1, 2, 3].map(rr => direction === "LONG" ? entry + riskPerUnit * rr : entry - riskPerUnit * rr);
    plan = {
      direction, entry, stopLoss, targets, riskAmount, riskPerUnit,
      positionUnits: riskAmount / riskPerUnit,
      rewardRisk: [1, 2, 3]
    };
    reasons.push("ریسک هر معامله حداکثر " + riskPercent + "% از موجودی تنظیم شده است");
  }

  return {
    direction, score, reasons, warnings, plan,
    indicators: {
      m5: { ema9: e9, ema21: e21, rsi14: r5, atr14: a5 },
      h1: { ema20: h1.ema20, ema50: h1.ema50, rsi14: h1.rsi14 },
      h4: { ema20: h4.ema20, ema50: h4.ema50, rsi14: h4.rsi14 }
    }
  };
}
