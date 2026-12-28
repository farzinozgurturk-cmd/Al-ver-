import test from "node:test";
import assert from "node:assert/strict";
import { calculateBrokerPositionSize } from "./risk-manager";
import { createManagedTrade, updateManagedTrade } from "./trade-manager";
import { runChronologicalBacktest } from "./backtest";
import { runSpecialistAgents, applySpecialistSafetyGate } from "./specialist-agents";
import { computeAdaptiveFusion, recordSpecialistOutcome } from "./fusion-engine";
import { evaluateEvidence } from "./evidence-evaluator";

const candles = Array.from({length:60},(_,i)=>({time:i*300000+1,open:100+i,high:102+i,low:99+i,close:101+i,volume:1000}));
const analysis = {
 direction:"LONG" as const, score:90, reasons:[], warnings:[],
 plan:{direction:"LONG" as const,entry:160,stopLoss:150,targets:[170,180,190],riskAmount:5,riskPerUnit:10,positionUnits:.5,rewardRisk:[1,2,3]},
 indicators:{m5:{ema9:160,ema21:155,rsi14:60,atr14:1},h1:{ema20:150,ema50:140,rsi14:60},h4:{ema20:145,ema50:135,rsi14:60}}
};
test("risk manager sizes broker lots under the 1% cap",()=>{
 const r=calculateBrokerPositionSize({equity:10000,riskPercent:0.5,entry:1.1,stopLoss:1.09,
  contract:{symbol:"EURUSD",tickSize:.0001,tickValuePerLot:10,lotStep:.01,minLot:.01,maxLot:100}});
 assert.equal(r.approved,true); assert.ok(r.actualRiskPercent<=0.500001);
});
test("trade manager realizes partial targets and closes remaining size at final target",()=>{
 const t=createManagedTrade({id:"t1",symbol:"BTCUSDT",direction:"LONG",entry:100,stopLoss:90,targets:[110,120],openedAt:1});
 const p=updateManagedTrade(t,110,2,.5);
 assert.equal(p.trade.status,"partial"); assert.equal(p.trade.remainingFraction,.5);
 const done=updateManagedTrade(p.trade,120,3);
 assert.equal(done.trade.status,"closed"); assert.equal(done.trade.remainingFraction,0);
 assert.equal(done.trade.realizedR,1.5);
});
test("backtest uses stop-first conservative handling when stop and target touch together",()=>{
 const rows=[
  {time:1,open:100,high:101,low:99,close:100,volume:1},
  {time:2,open:100,high:112,low:88,close:105,volume:1},
  {time:3,open:100,high:101,low:99,close:100,volume:1}
 ];
 const r=runChronologicalBacktest(rows,()=>({direction:"LONG",stopDistance:10,targetDistance:10}));
 assert.equal(r.trades.length,1); assert.equal(r.trades[0].netR,-1);
});
test("specialist agents execute and risk veto prevents a directional core decision",()=>{
 const agents=runSpecialistAgents({symbol:"XAUUSD",marketClass:"forex",now:999999999,
  candles:{m5:candles,h1:candles,h4:candles},analysis,news:[]});
 assert.equal(agents.length,10); assert.ok(agents.some(a=>a.agent==="gold"));
 const gated=applySpecialistSafetyGate({decision:"LONG" as const,warnings:[]},
  agents.map(a=>a.agent==="risk"?{...a,veto:true}:a));
 assert.equal(gated.decision,"NO_TRADE");
});

import { PaperBroker } from "./paper-trading";
import { reviewStrategyCandidates } from "./strategy-review";
import { ApiGatewayGuard } from "./api-gateway";
import { RuntimeMonitor } from "./observability";

test("paper broker records simulated fills and never exposes live execution",()=>{
 const broker=new PaperBroker(.001,0);
 const fill=broker.submit({id:"p1",symbol:"ETHUSDT",side:"BUY",quantity:2,createdAt:100},2000);
 assert.equal(fill.price,2000); assert.equal(fill.fee,4);
 assert.equal(broker.getPosition("ETHUSDT")?.quantity,2);
});
test("strategy review requires sample size and out-of-sample or paper validation",()=>{
 const base={strategyId:"s1",market:"crypto" as const,metrics:{strategyId:"s1",market:"crypto" as const,
  evaluated:120,wins:70,losses:50,breakeven:0,winRate:.58,expectancyR:.3,averageNetR:.3},maxDrawdownR:4,validation:"paper" as const};
 assert.equal(reviewStrategyCandidates([base])[0].eligible,true);
 assert.equal(reviewStrategyCandidates([{...base,validation:"in_sample"}])[0].eligible,false);
});
test("gateway rejects duplicate idempotency keys and limits requests",()=>{
 const g=new ApiGatewayGuard({bearerSecret:"x".repeat(40),windowMs:60000,maxRequests:2});
 const req={authorization:"Bearer "+"x".repeat(40),clientId:"client-1",idempotencyKey:"once",now:100000};
 assert.equal(g.authorize(req).allowed,true);
 assert.equal(g.authorize({...req,now:100001}).reason,"duplicate_request");
 assert.equal(g.authorize({...req,idempotencyKey:"second",now:100002}).allowed,true);
 assert.equal(g.authorize({...req,idempotencyKey:"third",now:100003}).reason,"rate_limited");
});
test("runtime monitor exposes component health and cycle counts",()=>{
 const m=new RuntimeMonitor();m.recordCycle(true,100);m.setHealth({name:"market-feed",status:"healthy",checkedAt:100});
 assert.equal(m.snapshot().metrics.cyclesSucceeded,1);assert.equal(m.snapshot().overall,"healthy");
});

import { coordinateSiloV19 } from "./silo-v19";
test("v1.9 SILO coordinator runs the specialist suite with the core consensus",()=>{
 const result=coordinateSiloV19({symbol:"XAUUSD",venue:"MT5",marketClass:"forex",marketType:"cfd",interval:"5m",
  now:999999999,candles:{m5:candles,h1:candles,h4:candles},engine:analysis,
  onchainEvidence:{provider:"mempool.space",observedAt:new Date(999999999).toISOString(),status:"available",
   mempool:{transactionCount:42000,virtualSize:12000000,totalFeesBtc:0,feeHistogramBuckets:8},
   recommendedFeesSatVb:{fastest:18,halfHour:12,hour:8,economy:3},tipHeight:800000,
   recentBlocks:[{height:799999,timestamp:999999000,transactionCount:2500,sizeBytes:1000000,medianFeeSatVb:10}],
   limitations:["No exchange-flow attribution"]}});
 assert.equal(result.specialistAgents.length,10);
 assert.equal(result.evidenceAssessment.engine,"JEV-evidence-judge");
 assert.ok(result.adaptiveFusion.weights.orderflow>0);
 const onchain=result.specialistAgents.find(a=>a.agent==="onchain");
 assert.equal(onchain.status,"active"); assert.equal(onchain.direction,"FLAT");
 assert.ok(result.specialistAgents.some(a=>a.agent==="fvg"));
 assert.ok(result.specialistAgents.some(a=>a.agent==="gold"));
 assert.ok(result.specialistAgents.some(a=>a.agent==="onchain"));
});

test("paper broker resets average entry to the fill price after a position reversal",()=>{
 const broker=new PaperBroker(0,0);
 broker.submit({id:"long",symbol:"BTCUSDT",side:"BUY",quantity:2,createdAt:1},100);
 broker.submit({id:"reverse",symbol:"BTCUSDT",side:"SELL",quantity:3,createdAt:2},110);
 const p=broker.getPosition("BTCUSDT")!;
 assert.equal(p.quantity,-1); assert.equal(p.averageEntry,110);
});

test("order-flow specialist requires aligned CVD and order-book imbalance",()=>{
 const agents=runSpecialistAgents({symbol:"BTCUSDT",marketClass:"crypto",now:999999999,
  candles:{m5:candles,h1:candles,h4:candles},analysis,
  orderflow:{provider:"Binance",observedAt:new Date(999999999).toISOString(),status:"available",
   cvd:{windowTrades:1000,takerBuyQuote:600,takerSellQuote:400,deltaQuote:200,deltaPercent:20},
   orderBook:{bidNotional:1200,askNotional:800,imbalancePercent:20,levels:100}}});
 const flow=agents.find(a=>a.agent==="orderflow");
 assert.equal(flow?.direction,"LONG");
});
test("adaptive fusion only calibrates specialists after 30 resolved outcomes",()=>{
 const agents=runSpecialistAgents({symbol:"BTCUSDT",marketClass:"crypto",now:999999999,
  candles:{m5:candles,h1:candles,h4:candles},analysis});
 const base=computeAdaptiveFusion(agents);
 const calibrated=computeAdaptiveFusion(agents,[{agent:"trend",samples:30,correct:27}]);
 assert.ok(calibrated.calibratedAgents.includes("trend"));
 assert.ok(calibrated.weights.trend>base.weights.trend);
 const next=recordSpecialistOutcome([{agent:"trend",samples:30,correct:27}],agents,"LONG");
 assert.equal(next.find(x=>x.agent==="trend")?.samples,31);
});
test("JEV-style evidence judge scores freshness and cross-agent agreement",()=>{
 const agents=runSpecialistAgents({symbol:"BTCUSDT",marketClass:"crypto",now:999999999,
  candles:{m5:candles,h1:candles,h4:candles},analysis});
 const assessment=evaluateEvidence({now:999999999,symbol:"BTCUSDT",agentReports:agents,
  orderflow:{provider:"Binance",observedAt:new Date(999999999).toISOString(),status:"available",
   cvd:{windowTrades:1000,takerBuyQuote:600,takerSellQuote:400,deltaQuote:200,deltaPercent:20},
   orderBook:{bidNotional:1200,askNotional:800,imbalancePercent:20,levels:100}}});
 assert.equal(assessment.engine,"JEV-evidence-judge");
 assert.ok(assessment.score>=30);
});
