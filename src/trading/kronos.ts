/**
 * Al ver — Kronos inference-service adapter (v1.3 foundation).
 *
 * Calls a separately hosted Kronos Python inference service. This file does
 * not embed model weights, download dependencies, or place orders.
 * Keep endpoint credentials server-side; never expose them to the browser.
 */

export interface KronosCandle {
  time: number; // Unix milliseconds; candle open time
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface KronosForecastRequest {
  symbol: string;
  venue: string; // e.g. BINANCE; explicitly identify spot vs perpetual in marketType
  marketType: "spot" | "perpetual";
  interval: string;
  history: KronosCandle[]; // chronological, completed candles only
  predictionLength: number;
}

export interface KronosForecastResponse {
  model: string;
  modelVersion: string;
  symbol: string;
  venue: string;
  marketType: "spot" | "perpetual";
  interval: string;
  generatedAt: string;
  inputLastCandleTime: number;
  forecast: KronosCandle[];
}

export interface KronosAdapterConfig {
  endpoint: string;
  apiKey: string;
  timeoutMs?: number;
}

function validCandle(c: KronosCandle): boolean {
  return [c.time, c.open, c.high, c.low, c.close, c.volume].every(Number.isFinite) &&
    c.time > 0 && c.open > 0 && c.high > 0 && c.low > 0 && c.close > 0 &&
    c.volume >= 0 && c.high >= Math.max(c.open, c.close, c.low) &&
    c.low <= Math.min(c.open, c.close, c.high);
}

function validateRequest(input: KronosForecastRequest): void {
  if (!input.symbol.trim() || !input.venue.trim() || !input.interval.trim()) {
    throw new Error("symbol, venue and interval are required");
  }
  if (!Number.isInteger(input.predictionLength) || input.predictionLength < 1 ||
      input.predictionLength > 256) {
    throw new Error("predictionLength must be an integer from 1 to 256");
  }
  if (!Array.isArray(input.history) || input.history.length < 32 ||
      input.history.some((c, i, a) => !validCandle(c) ||
        (i > 0 && c.time <= a[i - 1].time))) {
    throw new Error("history must contain at least 32 valid, chronological candles");
  }
}

function validateResponse(
  result: KronosForecastResponse,
  input: KronosForecastRequest
): KronosForecastResponse {
  if (result.symbol !== input.symbol || result.venue !== input.venue ||
      result.marketType !== input.marketType || result.interval !== input.interval) {
    throw new Error("Kronos response market identity does not match request");
  }
  const lastInputTime = input.history[input.history.length - 1].time;
  if (result.inputLastCandleTime !== lastInputTime ||
      !Array.isArray(result.forecast) ||
      result.forecast.length !== input.predictionLength ||
      result.forecast.some((c, i, a) => !validCandle(c) ||
        c.time <= lastInputTime || (i > 0 && c.time <= a[i - 1].time))) {
    throw new Error("Kronos response failed forecast integrity checks");
  }
  if (!result.model || !result.modelVersion || !Number.isFinite(Date.parse(result.generatedAt))) {
    throw new Error("Kronos response is missing model provenance");
  }
  return result;
}

/** Research-only forecast call. It never submits or prepares an exchange order. */
export async function forecastWithKronos(
  input: KronosForecastRequest,
  config: KronosAdapterConfig
): Promise<KronosForecastResponse> {
  validateRequest(input);
  const endpoint = new URL(config.endpoint);
  if (endpoint.protocol !== "https:" && endpoint.hostname !== "localhost" &&
      endpoint.hostname !== "127.0.0.1") {
    throw new Error("Kronos endpoint must use HTTPS outside localhost");
  }
  if (!config.apiKey.trim()) throw new Error("Kronos service API key is required");

  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), config.timeoutMs ?? 30_000);
  try {
    const response = await fetch(endpoint.toString(), {
      method: "POST",
      headers: {
        "content-type": "application/json",
        "authorization": "Bearer " + config.apiKey
      },
      body: JSON.stringify(input),
      signal: controller.signal
    });
    if (!response.ok) {
      throw new Error("Kronos service returned HTTP " + response.status);
    }
    const payload = await response.json() as KronosForecastResponse;
    return validateResponse(payload, input);
  } finally {
    clearTimeout(timeout);
  }
}
