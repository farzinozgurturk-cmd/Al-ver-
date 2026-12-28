/**
 * Al ver v1.10 — canonical seven-timeframe scheduling for three-candle forecasts.
 * Supported intervals: monthly, daily, 4h, 1h, 15m, 5m and 1m.
 * Forex future timestamps must be supplied by a session-aware calendar.
 */
export const KRONOS_FORECAST_INTERVALS = ["1M", "1d", "4h", "1h", "15m", "5m", "1m"] as const;
export type KronosForecastInterval = typeof KRONOS_FORECAST_INTERVALS[number];

const FIXED_INTERVAL_MS: Partial<Record<KronosForecastInterval, number>> = {
  "1d": 86_400_000,
  "4h": 14_400_000,
  "1h": 3_600_000,
  "15m": 900_000,
  "5m": 300_000,
  "1m": 60_000
};

export function isKronosForecastInterval(value: string): value is KronosForecastInterval {
  return (KRONOS_FORECAST_INTERVALS as readonly string[]).includes(value);
}

function nextUtcMonthOpen(timestamp: number): number {
  const d = new Date(timestamp);
  if (!Number.isFinite(timestamp) || timestamp <= 0 ||
      d.getUTCDate() !== 1 || d.getUTCHours() !== 0 || d.getUTCMinutes() !== 0 ||
      d.getUTCSeconds() !== 0 || d.getUTCMilliseconds() !== 0) {
    throw new Error("Monthly candle timestamp must be the first day of a month at 00:00 UTC");
  }
  return Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 1, 1);
}

export function nextCryptoForecastTimesV110(
  lastCompletedCandleOpen: number, interval: KronosForecastInterval
): [number, number, number] {
  if (!Number.isFinite(lastCompletedCandleOpen) || lastCompletedCandleOpen <= 0 ||
      !isKronosForecastInterval(interval)) throw new Error("Invalid last candle timestamp or unsupported interval");
  if (interval === "1M") {
    const first = nextUtcMonthOpen(lastCompletedCandleOpen);
    const second = nextUtcMonthOpen(first);
    const third = nextUtcMonthOpen(second);
    return [first, second, third];
  }
  const duration = FIXED_INTERVAL_MS[interval];
  if (!duration) throw new Error("Unsupported fixed forecast interval");
  return [lastCompletedCandleOpen + duration, lastCompletedCandleOpen + 2 * duration,
    lastCompletedCandleOpen + 3 * duration];
}

export interface KronosForexSessionCalendar {
  nextCandleOpenTimes(input: {
    symbol: string; interval: KronosForecastInterval; after: number; count: 3
  }): Promise<number[]>;
}

export async function nextForexForecastTimesV110(
  calendar: KronosForexSessionCalendar, symbol: string, interval: KronosForecastInterval,
  lastCompletedCandleOpen: number
): Promise<[number, number, number]> {
  if (!symbol.trim() || !Number.isFinite(lastCompletedCandleOpen) || lastCompletedCandleOpen <= 0 ||
      !isKronosForecastInterval(interval)) throw new Error("Invalid Forex forecast identity or interval");
  const values = await calendar.nextCandleOpenTimes({symbol, interval, after:lastCompletedCandleOpen, count:3});
  if (values.length !== 3 || values.some((t,i) => !Number.isSafeInteger(t) ||
      t <= lastCompletedCandleOpen || (i > 0 && t <= values[i-1]))) {
    throw new Error("Forex calendar must return exactly three increasing future candle-open times");
  }
  return values as [number, number, number];
}
