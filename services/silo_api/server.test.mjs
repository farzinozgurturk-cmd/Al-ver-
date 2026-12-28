import test from "node:test";import assert from "node:assert/strict";import {normalizeAlert,createHandler} from "./server.mjs";
const now=Date.now(),alert={provider:"tradingview",alertId:"tv-1",symbol:"BTCUSDT",timeframe:"5",direction:"LONG",close:"90000",firedAt:new Date(now).toISOString()};
test("normalizes fresh alert as research-only",()=>{const a=normalizeAlert(alert,now);assert.equal(a.source,"tradingview");assert.equal(a.payload.close,90000);assert.equal(a.payload.researchOnly,true);});
test("rejects stale alert and invalid direction",()=>{assert.throws(()=>normalizeAlert({...alert,firedAt:new Date(now-400000).toISOString()},now),/stale_or_invalid_timestamp/);assert.throws(()=>normalizeAlert({...alert,direction:"BUY"},now),/invalid_direction/);});
test("requires a database pool",()=>assert.throws(()=>createHandler({}),/database_pool_required/));
test("rejects non-positive close and future timestamps",()=>{assert.throws(()=>normalizeAlert({...alert,close:"0"},now),/invalid_close/);assert.throws(()=>normalizeAlert({...alert,firedAt:new Date(now+60000).toISOString()},now),/stale_or_invalid_timestamp/);});
