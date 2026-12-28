/**
 * Creates the next three candle-open timestamps for Kronos.
 * Forex timestamps must come from a broker/session calendar; never assume 24/7 trading.
 */
const INTERVAL_MS: Record<string, number> = {
  "1m": 60_000, "5m": 300_000, "15m": 900_000, "30m": 1_800_000,
  "1h": 3_600_000, "2h": 7_200_000, "4h": 14_400_000, "1d": 86_400_000
};
export function nextCryptoForecastTimes(lastCompletedCandleOpen: number, interval: string): [number, number, number] {
  const duration = INTERVAL_MS[interval];
  if (!Number.isFinite(lastCompletedCandleOpen) || lastCompletedCandleOpen <= 0 || !duration) {
    throw new Error("Unsupported crypto forecast timestamp or interval");
  }
  return [lastCompletedCandleOpen + duration, lastCompletedCandleOpen + 2 * duration,
    lastCompletedCandleOpen + 3 * duration];
}
export interface ForexSessionCalendar {
  nextCandleOpenTimes(input: { symbol: string; interval: string; after: number; count: 3 }): Promise<number[]>;
}
export async function nextForexForecastTimes(
  calendar: ForexSessionCalendar, symbol: string, interval: string, lastCompletedCandleOpen: number
): Promise<[number, number, number]> {
  const values = await calendar.nextCandleOpenTimes({ symbol, interval, after: lastCompletedCandleOpen, count: 3 });
  if (values.length !== 3 || values.some((t, i) => !Number.isFinite(t) || t <= lastCompletedCandleOpen ||
      (i > 0 && t <= values[i - 1]))) throw new Error("Forex calendar did not return three valid future candle times");
  return values as [number, number, number];
}
