/**
 * ChainGPT -> SILO normalizer.
 * ChainGPT AI Signal records are instrument-level sentiment, not venue/timeframe
 * candle signals. They are admitted only for an exact crypto base-symbol match,
 * with a fresh recordedAt timestamp, and are deliberately assigned a low,
 * fixed heuristic confidence because the API schema does not expose calibrated
 * per-signal confidence or venue/timeframe provenance.
 */
import type { NormalizedExternalOpinion } from "./silo";
import type { Direction } from "./engine";
import type { ChainGptSignalResponse } from "./chaingpt";

interface ChainGptCoin { symbol?: unknown }
interface ChainGptRecord {
  id?: unknown;
  sentiment?: unknown;
  recordedAt?: unknown;
  coin?: ChainGptCoin;
}
export interface ChainGptNormalizeContext {
  symbol: string;
  marketClass: "crypto" | "forex";
  now: number;
  maxAgeMs?: number;
}
function baseSymbol(symbol: string): string {
  const s = symbol.toUpperCase().replace(/[^A-Z0-9]/g, "");
  for (const quote of ["USDT", "USDC", "BUSD", "USD", "BTC", "ETH", "EUR"]) {
    if (s.endsWith(quote) && s.length > quote.length) return s.slice(0, -quote.length);
  }
  return s;
}
function recordsFrom(response: ChainGptSignalResponse): ChainGptRecord[] {
  const root = response as Record<string, unknown>;
  const outer = root.data && typeof root.data === "object" ? root.data as Record<string, unknown> : undefined;
  const rows = outer?.data;
  return Array.isArray(rows) ? rows.filter((x): x is ChainGptRecord => !!x && typeof x === "object") : [];
}
export function normalizeChainGptForSilo(
  response: ChainGptSignalResponse,
  context: ChainGptNormalizeContext
): NormalizedExternalOpinion[] {
  if (context.marketClass !== "crypto" || !context.symbol.trim() || !Number.isFinite(context.now) || context.now <= 0) return [];
  const maxAge = Math.max(10_000, context.maxAgeMs ?? 300_000);
  const target = baseSymbol(context.symbol);
  const valid: Array<{ id?: string; timestamp: number; direction: Direction }> = recordsFrom(response).flatMap((r): Array<{ id?: string; timestamp: number; direction: Direction }> => {
    const coin = r.coin && typeof r.coin === "object" ? r.coin.symbol : undefined;
    if (typeof coin !== "string" || baseSymbol(coin) !== target) return [];
    if (typeof r.recordedAt !== "string") return [];
    const timestamp = Date.parse(r.recordedAt);
    if (!Number.isFinite(timestamp) || timestamp > context.now || context.now - timestamp > maxAge) return [];
    const sentiment = typeof r.sentiment === "string" ? r.sentiment.toLowerCase() : "";
    const direction: Direction | null = sentiment === "bullish" ? "LONG" : sentiment === "bearish" ? "SHORT" : sentiment === "neutral" ? "FLAT" : null;
    if (!direction) return [];
    return [{ id: typeof r.id === "string" ? r.id : undefined, timestamp, direction }];
  }).sort((a, b) => b.timestamp - a.timestamp);
  if (!valid.length) return [];
  const latestTime = valid[0].timestamp;
  const latest = valid.filter((x) => x.timestamp === latestTime);
  const directions = new Set<Direction>(latest.map((x) => x.direction));
  const direction: Direction = directions.size === 1 ? latest[0].direction : "FLAT";
  const observedAt = new Date(latestTime).toISOString();
  return [{
    provider: "chaingpt",
    scope: "instrument_sentiment",
    symbol: context.symbol.toUpperCase(),
    venue: "AGGREGATED",
    marketClass: "crypto",
    marketType: "spot",
    interval: "instrument",
    direction,
    confidence: direction === "FLAT" ? 0 : 45,
    observedAt,
    validUntil: new Date(latestTime + maxAge).toISOString(),
    sourceId: latest.map((x) => x.id).filter(Boolean).join(",") || "latest-signal"
  }];
}
