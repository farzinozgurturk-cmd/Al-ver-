/**
 * Al ver three-candle forecast display contract.
 * Keep observed candles and model forecasts visually separate in the chart.
 */
import type { Candle } from "./engine";
import type { KronosForecastResponse } from "./kronos";

export interface ForecastChartPoint extends Candle {
  source: "observed" | "forecast";
  forecastStep?: 1 | 2 | 3;
}
export interface ThreeCandleForecastView {
  symbol: string; venue: string; interval: string; generatedAt: string;
  inputLastCandleTime: number;
  historical: ForecastChartPoint[];
  forecast: ForecastChartPoint[];
  researchOnly: true;
  warnings: string[];
}

export function buildThreeCandleForecastView(
  history: Candle[], result: KronosForecastResponse
): ThreeCandleForecastView {
  if (result.forecast.length !== 3) throw new Error("The chart requires exactly three forecast candles");
  if (!history.length || history[history.length - 1].time !== result.inputLastCandleTime) {
    throw new Error("Forecast does not match the displayed historical cutoff");
  }
  return {
    symbol: result.symbol, venue: result.venue, interval: result.interval,
    generatedAt: result.generatedAt, inputLastCandleTime: result.inputLastCandleTime,
    historical: history.map(c => ({ ...c, source: "observed" })),
    forecast: result.forecast.map((c, i) => ({ ...c, source: "forecast", forecastStep: (i + 1) as 1 | 2 | 3 })),
    researchOnly: true, warnings: [...result.warnings]
  };
}
