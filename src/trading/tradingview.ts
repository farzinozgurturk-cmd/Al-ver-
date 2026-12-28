/**
 * TradingView alert intake for Al ver / SILO.
 * Server-side only. Validates incoming alert data; no order placement.
 */
export type TradingViewDirection = "LONG" | "SHORT" | "FLAT";
export interface TradingViewAlertPayload {
  token: string; source: "tradingview"; symbol: string; exchange: string;
  timeframe: string; direction: TradingViewDirection; close: number;
  alertId: string; firedAt: string; strategy?: string;
}
export interface NormalizedTradingViewAlert {
  provider: "tradingview"; symbol: string; venue: string; timeframe: string;
  direction: TradingViewDirection; close: number; alertId: string;
  firedAt: string; strategy?: string; receivedAt: number; researchOnly: true;
}
export function normalizeTradingViewAlert(input: unknown, expectedToken: string, now = Date.now(), maxAgeMs = 5 * 60_000): NormalizedTradingViewAlert {
  if (!expectedToken || expectedToken.length < 24) throw new Error("A strong server-side TradingView alert token is required");
  if (!input || typeof input !== "object") throw new Error("Alert body must be a JSON object");
  const p = input as Partial<TradingViewAlertPayload>;
  if (p.token !== expectedToken) throw new Error("TradingView alert authentication failed");
  if (p.source !== "tradingview" || !p.symbol?.trim() || !p.exchange?.trim() || !p.timeframe?.trim() || !p.alertId?.trim())
    throw new Error("TradingView alert identity is incomplete");
  if (!["LONG", "SHORT", "FLAT"].includes(p.direction ?? "")) throw new Error("Unsupported alert direction");
  const close = typeof p.close === "number" ? p.close : Number(p.close);
  if (!Number.isFinite(close) || close <= 0) throw new Error("Invalid alert close price");
  const fired = Date.parse(p.firedAt ?? "");
  if (!Number.isFinite(fired) || fired > now + 30_000 || now - fired > maxAgeMs) throw new Error("TradingView alert is stale or has an invalid timestamp");
  return { provider: "tradingview", symbol: p.symbol, venue: p.exchange, timeframe: p.timeframe,
    direction: p.direction as TradingViewDirection, close, alertId: p.alertId,
    firedAt: new Date(fired).toISOString(), strategy: p.strategy, receivedAt: now, researchOnly: true };
}
export const TRADINGVIEW_ALERT_TEMPLATE = JSON.stringify({
  token: "REPLACE_WITH_LONG_RANDOM_SECRET", source: "tradingview", symbol: "{{ticker}}",
  exchange: "{{exchange}}", timeframe: "{{interval}}", direction: "FLAT",
  close: "{{close}}", alertId: "{{time}}-{{ticker}}", firedAt: "{{timenow}}",
  strategy: "Al ver research alert"
});
