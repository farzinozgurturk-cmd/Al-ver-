import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const make = (offset=0) => Array.from({length:60},(_,i)=>{
  const close=100+offset+i*0.08+Math.sin(i/3)*0.15;
  return {time:1700000000000+i*300000,open:close-0.03,high:close+0.12,low:close-0.12,close,volume:1000+(i%7)*25};
});
const payload={symbol:"BTCUSDT",venue:"BINANCE",marketType:"spot",interval:"5m",
  timeframes:{m5:make(0),h1:make(0),h4:make(0)},provenance:{test:true},
  cvdEvidence:{provider:"Binance public aggregate trades",symbol:"BTCUSDT",marketType:"spot",status:"available",
    windowTrades:1000,takerBuyQuote:65000,takerSellQuote:35000,deltaQuote:30000,deltaPercent:30,
    signal:"BUY_PRESSURE",observedAt:new Date().toISOString(),limitations:[]}};
const outputDir = mkdtempSync(join(tmpdir(), "alver-paper-"));
const run=spawnSync("npx",["--yes","tsx","scripts/silo_local_runner.ts"],{
  input:JSON.stringify(payload),encoding:"utf8",timeout:120000,
  env:{...process.env,ALVER_OUTPUT_DIR:outputDir}
});
assert.equal(run.status,0,run.stderr);
const result=JSON.parse(run.stdout);
assert.equal(result.researchOnly,true);
assert.equal(result.executionEnabled,false);
assert.equal(result.paperTrading.enabled,true);
assert.equal(result.paperTrading.mode,"PAPER");
assert.ok(Number.isFinite(result.paperTrading.snapshot.equity));
const savedState = JSON.parse(readFileSync(join(outputDir,"paper_portfolio.json"),"utf8"));
assert.equal(savedState.schemaVersion,1);
assert.ok(Array.isArray(savedState.positions));
assert.ok(Number.isFinite(savedState.updatedAt));
rmSync(outputDir,{recursive:true,force:true});
const paperTest=spawnSync("npx",["--yes","tsx","scripts/paper-trading.test.ts"],{encoding:"utf8",timeout:120000});
assert.equal(paperTest.status,0,paperTest.stderr || paperTest.stdout);
assert.equal(result.silo.specialistAgents.length,11);
assert.ok(result.silo.specialistAgents.some(a=>a.agent==="cvd" && a.direction==="LONG"));
assert.ok(result.silo.specialistAgents.some(a=>a.agent==="orderflow"));
assert.ok(result.silo.specialistAgents.some(a=>a.agent==="onchain" && a.status==="insufficient_data"));
assert.ok(["LONG","SHORT","NO_TRADE"].includes(result.silo.decision));
console.log("Local SILO smoke test passed: 11 specialists incl. CVD and Order Flow; research-only; no execution.");
