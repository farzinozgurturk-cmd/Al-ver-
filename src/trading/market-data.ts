/**
 * Al ver market-data boundaries — v1.5.
 * Server-side only. Read-only market data; no order methods are exposed.
 * A CCXT exchange instance can be passed through the structural port below.
 * MT5 requires a separately deployed, authenticated read-only bridge.
 */

import type { Candle } from "./engine";

export type MarketClass = "forex" | "crypto";
export type CryptoMarketType = "spot" | "perpetual";
export type ForexMarketType = "spot" | "cfd";

export interface InstrumentIdentity {
  marketClass: MarketClass;
  symbol: string;
  venue: string;
  marketType: CryptoMarketType | ForexMarketType;
  base?: string;
  quote?: string;
}

export interface NormalizedOrderBook {
  bids: Array<[number, number]>;
  asks: Array<[number, number]>;
  timestamp: number;
}
export interface NormalizedFunding {
  rate: number;
  nextFundingTime?: number;
  timestamp: number;
}
export interface NormalizedOpenInterest {
  amount: number;
  timestamp: number;
}
export interface MarketSnapshot {
  instrument: InstrumentIdentity;
  timeframe: string;
  candles: Candle[];
  orderBook?: NormalizedOrderBook;
  funding?: NormalizedFunding;
  openInterest?: NormalizedOpenInterest;
  observedAt: number;
  source: string;
}

export interface CcxtReadOnlyPort {
  id: string;
  fetchOHLCV(symbol: string, timeframe?: string, since?: number, limit?: number): Promise<Array<[number, number, number, number, number, number]>>;
  fetchOrderBook?(symbol: string, limit?: number): Promise<{ bids: number[][]; asks: number[][]; timestamp?: number | null }>;
  fetchFundingRate?(symbol: string): Promise<{ fundingRate?: number | null; fundingTimestamp?: number | null; timestamp?: number | null }>;
  fetchOpenInterest?(symbol: string): Promise<{ openInterestAmount?: number | null; timestamp?: number | null }>;
}

/** Read-only crypto market data through a CCXT-compatible exchange instance. */
export async function fetchCryptoSnapshot(
  exchange: CcxtReadOnlyPort,
  input: { symbol: string; marketType: CryptoMarketType; timeframe: string; limit?: number; includeDerivatives?: boolean },
  now = Date.now()
): Promise<MarketSnapshot> {
  if (!exchange.id || !input.symbol.trim() || !input.timeframe.trim()) throw new Error("Exchange, symbol and timeframe are required");
  const rows = await exchange.fetchOHLCV(input.symbol, input.timeframe, undefined, Math.min(1000, Math.max(60, Math.floor(input.limit ?? 250))));
  const candles: Candle[] = rows.map(r => ({ time: r[0], open: r[1], high: r[2], low: r[3], close: r[4], volume: r[5] }));
  validateCandles(candles);
  const snapshot: MarketSnapshot = {
    instrument: { marketClass: "crypto", symbol: input.symbol, venue: exchange.id.toUpperCase(), marketType: input.marketType },
    timeframe: input.timeframe, candles, observedAt: now, source: "CCXT:" + exchange.id
  };
  if (input.includeDerivatives && input.marketType === "perpetual") {
    const [book, funding, oi] = await Promise.all([
      exchange.fetchOrderBook ? exchange.fetchOrderBook(input.symbol, 20) : Promise.resolve(undefined),
      exchange.fetchFundingRate ? exchange.fetchFundingRate(input.symbol) : Promise.resolve(undefined),
      exchange.fetchOpenInterest ? exchange.fetchOpenInterest(input.symbol) : Promise.resolve(undefined)
    ]);
    if (book) snapshot.orderBook = { bids: book.bids as Array<[number, number]>, asks: book.asks as Array<[number, number]>, timestamp: book.timestamp ?? now };
    if (funding?.fundingRate != null) snapshot.funding = { rate: funding.fundingRate, nextFundingTime: funding.fundingTimestamp ?? undefined, timestamp: funding.timestamp ?? now };
    if (oi?.openInterestAmount != null) snapshot.openInterest = { amount: oi.openInterestAmount, timestamp: oi.timestamp ?? now };
  }
  return snapshot;
}

export interface Mt5BridgeConfig { endpoint: string; bearerToken: string; timeoutMs?: number; }
export interface Mt5BridgeResponse { symbol: string; timeframe: string; candles: Candle[]; observedAt: number; }

/** Calls a separately deployed MT5 read-only bridge; never sends trading commands. */
export async function fetchForexCandles(
  config: Mt5BridgeConfig,
  input: { symbol: string; timeframe: string; limit?: number }
): Promise<MarketSnapshot> {
  const url = new URL(config.endpoint);
  if (url.protocol !== "https:" && url.hostname !== "localhost" && url.hostname !== "127.0.0.1") throw new Error("MT5 bridge must use HTTPS");
  if (!config.bearerToken.trim()) throw new Error("MT5 bridge token is required");
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), config.timeoutMs ?? 15000);
  try {
    const response = await fetch(url.toString(), {
      method: "POST",
      headers: { authorization: "Bearer " + config.bearerToken, "content-type": "application/json" },
      body: JSON.stringify({ action: "read_candles", symbol: input.symbol, timeframe: input.timeframe, limit: Math.min(1000, Math.max(60, Math.floor(input.limit ?? 250))) }),
      signal: controller.signal
    });
    if (!response.ok) throw new Error("MT5 bridge HTTP " + response.status);
    const data = await response.json() as Mt5BridgeResponse;
    if (data.symbol !== input.symbol || data.timeframe !== input.timeframe || !Number.isFinite(data.observedAt)) throw new Error("MT5 bridge response identity is invalid");
    validateCandles(data.candles);
    return {
      instrument: { marketClass: "forex", symbol: data.symbol, venue: "MT5", marketType: "cfd" },
      timeframe: data.timeframe, candles: data.candles, observedAt: data.observedAt, source: "MT5-read-only-bridge"
    };
  } finally { clearTimeout(timer); }
}

export interface MarketNewsItem { id: string; source: string; title: string; url: string; publishedAt: number; symbols?: string[]; }
export interface EconomicEvent { id: string; source: string; title: string; currency?: string; impact: "low" | "medium" | "high"; scheduledAt: number; actual?: string; forecast?: string; previous?: string; }
export interface NewsCalendarPort {
  fetchNews(input: { since: number; symbols?: string[] }): Promise<MarketNewsItem[]>;
  fetchEconomicCalendar(input: { from: number; to: number; currencies?: string[] }): Promise<EconomicEvent[]>;
}

function validateCandles(candles: Candle[]): void {
  if (!Array.isArray(candles) || candles.length < 2) throw new Error("At least two candles are required");
  for (let i = 0; i < candles.length; i++) {
    const c = candles[i];
    if (![c.time, c.open, c.high, c.low, c.close, c.volume].every(Number.isFinite) ||
      c.time <= 0 || c.open <= 0 || c.high < Math.max(c.open, c.close, c.low) ||
      c.low > Math.min(c.open, c.close, c.high) || c.volume < 0 ||
      (i > 0 && c.time <= candles[i - 1].time)) throw new Error("Invalid or unordered OHLCV candles");
  }
}
