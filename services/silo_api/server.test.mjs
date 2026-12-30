import test from "node:test";import assert from "node:assert/strict";import {normalizeAlert,createHandler} from "./server.mjs";
const now=Date.now(),alert={provider:"tradingview",alertId:"tv-1",symbol:"BTCUSDT",timeframe:"5",direction:"LONG",close:"90000",firedAt:new Date(now).toISOString()};
test("normalizes fresh alert as research-only",()=>{const a=normalizeAlert(alert,now);assert.equal(a.source,"tradingview");assert.equal(a.payload.close,90000);assert.equal(a.payload.researchOnly,true);});
test("rejects stale alert and invalid direction",()=>{assert.throws(()=>normalizeAlert({...alert,firedAt:new Date(now-400000).toISOString()},now),/stale_or_invalid_timestamp/);assert.throws(()=>normalizeAlert({...alert,direction:"BUY"},now),/invalid_direction/);});
test("requires a database pool",()=>assert.throws(()=>createHandler({}),/database_pool_required/));
test("rejects non-positive close and future timestamps",()=>{assert.throws(()=>normalizeAlert({...alert,close:"0"},now),/invalid_close/);assert.throws(()=>normalizeAlert({...alert,firedAt:new Date(now+60000).toISOString()},now),/stale_or_invalid_timestamp/);});

import {evaluateResearchResult} from "./server.mjs";
test("runs SILO v1.9 specialists on worker-supplied multi-timeframe candles",()=>{
 const make=(step)=>Array.from({length:60},(_,i)=>{const p=100+i*0.1;return {time:1700000000000+i*step,open:p,high:p+0.2,low:p-0.2,close:p+0.1,volume:100+i};});
 const result=evaluateResearchResult({symbol:"BTCUSDT",venue:"BINANCE"},{marketClass:"crypto",marketType:"spot",interval:"5m",timeframes:{m5:make(300000),h1:make(3600000),h4:make(14400000)}},1800000000000);
 assert.equal(result.researchOnly,true);
 assert.equal(result.silo.specialistAgents.length,11);
 assert.ok(result.silo.specialistAgents.some(a=>a.agent==="onchain" && a.status==="insufficient_data"));
 assert.equal(result.provenance.sizingReferenceEquity,1);
});
