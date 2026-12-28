/**
 * Al ver — three-candle Kronos inference adapter (v1.7).
 * Server-side only. Forecasts are advisory; this module never places orders.
 */
export interface KronosCandle {
  time: number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}
export type KronosMarketType = "spot" | "perpetual" | "cfd";
export interface KronosForecastRequest {
  symbol: string;
  venue: string;
  marketClass: "crypto" | "forex";
  marketType: KronosMarketType;
  interval: string;
  history: KronosCandle[]; // 400–512 completed candles, oldest first
  historyIsClosed: true;
  futureTimestamps: [number, number, number]; // session-aware candle-open times
  predictionLength: 3;
}
export interface KronosForecastResponse {
  model: string;
  modelVersion: string;
  modelSourceCommit: string;
  symbol: string;
  venue: string;
  marketClass: "crypto" | "forex";
  marketType: KronosMarketType;
  interval: string;
  generatedAt: string;
  inputLastCandleTime: number;
  forecast: [KronosCandle, KronosCandle, KronosCandle];
  warnings: string[];
  researchOnly: true;
}
export interface KronosAdapterConfig {
  endpoint: string;
  apiKey: string;
  timeoutMs?: number;
}
function validCandle(c: KronosCandle): boolean {
  return [c.time,c.open,c.high,c.low,c.close,c.volume].every(Number.isFinite) &&
    c.time > 0 && c.open > 0 && c.high > 0 && c.low > 0 && c.close > 0 &&
    c.volume >= 0 && c.high >= Math.max(c.open,c.close,c.low) &&
    c.low <= Math.min(c.open,c.close,c.high);
}
function validateRequest(input: KronosForecastRequest): void {
  if (!input.symbol.trim() || !input.venue.trim() || !input.interval.trim()) {
    throw new Error("symbol, venue and interval are required");
  }
  if (input.predictionLength !== 3) throw new Error("Al ver requires exactly three forecast candles");
  if (input.historyIsClosed !== true) throw new Error("Only completed historical candles may be forecast");
  if (!Array.isArray(input.history) || input.history.length < 400 || input.history.length > 512 ||
      input.history.some((c,i,a) => !validCandle(c) || (i > 0 && c.time <= a[i-1].time))) {
    throw new Error("history must contain 400–512 valid, chronological, completed candles");
  }
  const last = input.history[input.history.length - 1].time;
  if (input.futureTimestamps.length !== 3 ||
      input.futureTimestamps.some(t => !Number.isFinite(t) || t <= last) ||
      input.futureTimestamps[0] >= input.futureTimestamps[1] ||
      input.futureTimestamps[1] >= input.futureTimestamps[2]) {
    throw new Error("three unique, chronological, future candle timestamps are required");
  }
}
function validateResponse(result: KronosForecastResponse, input: KronosForecastRequest): KronosForecastResponse {
  if (result.symbol !== input.symbol || result.venue !== input.venue ||
      result.marketClass !== input.marketClass || result.marketType !== input.marketType ||
      result.interval !== input.interval) throw new Error("Kronos response market identity does not match request");
  const lastInputTime = input.history[input.history.length - 1].time;
  if (result.inputLastCandleTime !== lastInputTime || !Array.isArray(result.forecast) ||
      result.forecast.length !== 3 ||
      result.forecast.some((c,i) => !validCandle(c) || c.time !== input.futureTimestamps[i])) {
    throw new Error("Kronos response failed three-candle integrity checks");
  }
  if (!result.model || !result.modelVersion || !result.modelSourceCommit ||
      result.researchOnly !== true || !Array.isArray(result.warnings) ||
      !Number.isFinite(Date.parse(result.generatedAt))) {
    throw new Error("Kronos response is missing provenance or research-only marker");
  }
  return result;
}
export async function forecastWithKronos(
  input: KronosForecastRequest, config: KronosAdapterConfig
): Promise<KronosForecastResponse> {
  validateRequest(input);
  const endpoint = new URL(config.endpoint);
  if (endpoint.protocol !== "https:" && endpoint.hostname !== "localhost" &&
      endpoint.hostname !== "127.0.0.1") throw new Error("Kronos endpoint must use HTTPS outside localhost");
  if (!config.apiKey.trim()) throw new Error("Kronos service API key is required");
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), config.timeoutMs ?? 60_000);
  try {
    const response = await fetch(endpoint.toString(), {
      method: "POST",
      headers: {"content-type":"application/json","authorization":"Bearer " + config.apiKey},
      body: JSON.stringify(input), signal: controller.signal
    });
    if (!response.ok) throw new Error("Kronos service returned HTTP " + response.status);
    return validateResponse(await response.json() as KronosForecastResponse, input);
  } finally { clearTimeout(timeout); }
}
