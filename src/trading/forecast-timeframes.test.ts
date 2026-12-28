import { test } from "node:test";
import { strict as assert } from "node:assert";
import {
  KRONOS_FORECAST_INTERVALS, nextCryptoForecastTimesV110, nextForexForecastTimesV110
} from "./forecast-timeframes";

test("exposes exactly the seven requested intervals", () => {
  assert.deepEqual(KRONOS_FORECAST_INTERVALS, ["1M","1d","4h","1h","15m","5m","1m"]);
});

test("calculates three monthly opens using calendar months", () => {
  const start = Date.UTC(2026, 0, 1);
  assert.deepEqual(nextCryptoForecastTimesV110(start, "1M"), [
    Date.UTC(2026,1,1), Date.UTC(2026,2,1), Date.UTC(2026,3,1)
  ]);
});

test("calculates three fixed-interval forecast opens", () => {
  const start = Date.UTC(2026,0,1);
  assert.deepEqual(nextCryptoForecastTimesV110(start, "15m"), [
    start+900_000, start+1_800_000, start+2_700_000
  ]);
});

test("rejects a monthly timestamp that is not a UTC month open", () => {
  assert.throws(() => nextCryptoForecastTimesV110(Date.UTC(2026,0,2), "1M"));
});

test("uses session calendar for Forex and validates exactly three timestamps", async () => {
  const start = Date.UTC(2026,0,2);
  const calendar = {nextCandleOpenTimes: async () => [start+60_000,start+120_000,start+180_000]};
  assert.deepEqual(await nextForexForecastTimesV110(calendar,"EURUSD","1m",start),[
    start+60_000,start+120_000,start+180_000
  ]);
  const broken = {nextCandleOpenTimes: async () => [start+60_000,start+60_000,start+180_000]};
  await assert.rejects(() => nextForexForecastTimesV110(broken,"EURUSD","1m",start));
});
