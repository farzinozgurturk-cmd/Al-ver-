/**
 * Al ver v1.9 — chronological, single-position OHLC backtest harness.
 * Conservative intrabar rule: if stop and target touch in one candle, stop wins.
 * Signals are generated from history ending before the entry candle (no look-ahead).
 */
import type { Candle, Direction } from "./engine";
export interface BacktestSignal { direction: Direction; stopDistance: number; targetDistance: number; }
export interface BacktestConfig { feeBps?: number; slippageBps?: number; riskFraction?: number; }
export interface BacktestTrade { entryTime: number; exitTime: number; direction: "LONG" | "SHORT"; entry: number; exit: number; netR: number; outcome: "win" | "loss" | "breakeven"; }
export interface BacktestResult { trades: BacktestTrade[]; winRate: number; expectancyR: number; profitFactor: number; maxDrawdownR: number; totalNetR: number; }
export type BacktestStrategy = (history: readonly Candle[], index: number) => BacktestSignal;
export function runChronologicalBacktest(candles: Candle[], strategy: BacktestStrategy, config: BacktestConfig = {}): BacktestResult {
  if (candles.length < 3) throw new Error("Backtest requires at least three candles");
  for (let i=0;i<candles.length;i++) {
    const c=candles[i];
    if (![c.time,c.open,c.high,c.low,c.close,c.volume].every(Number.isFinite) || c.open<=0 ||
      c.low>Math.min(c.open,c.close) || c.high<Math.max(c.open,c.close) || c.volume<0 ||
      (i>0 && c.time<=candles[i-1].time)) throw new Error("Invalid chronological OHLCV data");
  }
  const fee = Math.max(0, config.feeBps ?? 0) / 10000;
  const slip = Math.max(0, config.slippageBps ?? 0) / 10000;
  const riskFraction = config.riskFraction ?? 0.005;
  if (!(riskFraction > 0 && riskFraction <= 0.01)) throw new Error("Risk fraction must be above zero and at most 1%");
  const trades: BacktestTrade[] = [];
  let i=1, equity=0, peak=0, maxDrawdown=0;
  while (i<candles.length-1) {
    const signal = strategy(candles.slice(0,i), i);
    if (signal.direction === "FLAT" || !(signal.stopDistance>0) || !(signal.targetDistance>0)) { i++; continue; }
    const entryBar=candles[i], entry=signal.direction==="LONG" ? entryBar.open*(1+slip) : entryBar.open*(1-slip);
    const stop=signal.direction==="LONG" ? entry-signal.stopDistance : entry+signal.stopDistance;
    const target=signal.direction==="LONG" ? entry+signal.targetDistance : entry-signal.targetDistance;
    let exit=entry, exitTime=entryBar.time, grossR=0;
    for (let j=i;j<candles.length;j++) {
      const c=candles[j];
      const stopHit=signal.direction==="LONG" ? c.low<=stop : c.high>=stop;
      const targetHit=signal.direction==="LONG" ? c.high>=target : c.low<=target;
      if (stopHit || targetHit) {
        const stopped=stopHit; // stop wins when both levels are touched in the same OHLC bar
        exit=stopped ? stop : target; exitTime=c.time;
        grossR=stopped ? -1 : signal.targetDistance/signal.stopDistance;
        const costs=(fee+slip)*2*entry/signal.stopDistance;
        const netR=grossR-costs;
        trades.push({entryTime:entryBar.time,exitTime,direction:signal.direction,entry,exit,netR,
          outcome:netR>0?"win":netR<0?"loss":"breakeven"});
        equity+=netR; peak=Math.max(peak,equity); maxDrawdown=Math.max(maxDrawdown,peak-equity);
        i=j+1; break;
      }
      if (j===candles.length-1) i=candles.length;
    }
  }
  const wins=trades.filter(t=>t.netR>0), losses=trades.filter(t=>t.netR<0);
  const grossWins=wins.reduce((s,t)=>s+t.netR,0), grossLoss=Math.abs(losses.reduce((s,t)=>s+t.netR,0));
  return { trades, winRate:trades.length?wins.length/trades.length:0,
    expectancyR:trades.length?trades.reduce((s,t)=>s+t.netR,0)/trades.length:0,
    profitFactor:grossLoss?grossWins/grossLoss:grossWins?Infinity:0,
    maxDrawdownR:maxDrawdown,totalNetR:equity };
}
