import http from "node:http";
import {timingSafeEqual} from "node:crypto";
import {readFile} from "node:fs/promises";
import pg from "pg";
import {pathToFileURL} from "node:url";
import {analyzeMarket} from "../../src/trading/engine.ts";
import {coordinateSiloV19} from "../../src/trading/silo-v19.ts";
const {Pool}=pg, MAX_BODY=65536, LEASE_MS=90000;
const secretOK=(a,b)=>{if(!a||!b)return false;const x=Buffer.from(String(a)),y=Buffer.from(String(b));return x.length===y.length&&timingSafeEqual(x,y);};
const bearer=req=>(req.headers.authorization||"").startsWith("Bearer ")?req.headers.authorization.slice(7):"";
const send=(res,status,data)=>{res.writeHead(status,{"content-type":"application/json; charset=utf-8","cache-control":"no-store"});res.end(data===null?"":JSON.stringify(data));};
async function body(req){let raw="",n=0;for await(const c of req){n+=c.length;if(n>MAX_BODY)throw Object.assign(Error("payload_too_large"),{status:413});raw+=c.toString("utf8");}try{return JSON.parse(raw);}catch{throw Object.assign(Error("invalid_json"),{status:400});}}
export function normalizeAlert(v,now=Date.now()){
 if(!v||typeof v!=="object"||Array.isArray(v))throw Error("invalid_payload");
 const source=String(v.provider??v.source??"").trim().toLowerCase(),externalId=String(v.alertId??v.externalId??"").trim();
 const symbol=String(v.symbol??"").trim().toUpperCase(),timeframe=String(v.timeframe??"").trim(),direction=String(v.direction??"").trim().toUpperCase(),close=Number(v.close),fired=Date.parse(v.firedAt??"");
 if(source!=="tradingview"||!externalId||!symbol||!timeframe)throw Error("invalid_alert_identity");
 if(!["LONG","SHORT","FLAT"].includes(direction))throw Error("invalid_direction");
 if(!Number.isFinite(close)||close<=0)throw Error("invalid_close");
 if(!Number.isFinite(fired)||fired>now+30000||now-fired>300000)throw Error("stale_or_invalid_timestamp");
 return {source,externalId,payload:{...v,provider:source,symbol,timeframe,direction,close,firedAt:new Date(fired).toISOString(),receivedAt:now,researchOnly:true}};
}
export function evaluateResearchResult(jobPayload,result,nowMs) {
 const tf=result.timeframes;
 if(!tf || !Array.isArray(tf.m5) || !Array.isArray(tf.h1) || !Array.isArray(tf.h4)) throw Error("worker_result_missing_timeframes");
 const marketClass=result.marketClass, marketType=result.marketType;
 if(!["crypto","forex"].includes(marketClass) || !["spot","perpetual","cfd"].includes(marketType)) throw Error("invalid_market_class_or_type");
 if((marketClass==="crypto" && marketType==="cfd") || (marketClass==="forex" && marketType!=="cfd")) throw Error("market_type_mismatch");
 const candles={m5:tf.m5,h1:tf.h1,h4:tf.h4};
 const engine=analyzeMarket(candles,{accountEquity:1,riskPercent:0.5});
 const input={symbol:String(jobPayload.symbol),venue:String(jobPayload.venue),marketClass,marketType,interval:String(result.interval || "5m"),now:nowMs,candles,engine};
 if(result.kronosForecast) input.kronos=result.kronosForecast;
 const silo=coordinateSiloV19(input);
 return {silo,engine,provenance:{marketDataSource:result.marketDataSource || "worker-supplied",sizingReferenceEquity:1,sizingNote:"Normalized research-only reference; not the user's account equity.",evaluatedAt:new Date(nowMs).toISOString()},researchOnly:true};
}
export function createHandler({env=process.env,pool,now=()=>Date.now()}={}){
 if(!pool)throw Error("database_pool_required");
 return async(req,res)=>{
  const url=new URL(req.url??"/","http://localhost");
  if(req.method==="GET"&&url.pathname==="/health"){try{await pool.query("SELECT 1");return send(res,200,{ok:true,service:"alver-silo-api",database:"ready",researchOnly:true});}catch{return send(res,503,{ok:false,database:"unavailable"});}}
  if(req.method==="POST"&&url.pathname==="/v1/alerts"){
   if(!secretOK(bearer(req),env.SILO_INGEST_TOKEN))return send(res,401,{error:"unauthorized"});
   try{const a=normalizeAlert(await body(req),now()),q=await pool.query("INSERT INTO silo_jobs(source,external_id,payload) VALUES($1,$2,$3::jsonb) ON CONFLICT(source,external_id) DO NOTHING RETURNING id,status",[a.source,a.externalId,JSON.stringify(a.payload)]);
    if(!q.rowCount){const old=await pool.query("SELECT id,status FROM silo_jobs WHERE source=$1 AND external_id=$2",[a.source,a.externalId]);return send(res,200,{accepted:true,duplicate:true,jobId:old.rows[0].id,status:old.rows[0].status,researchOnly:true});}
    return send(res,202,{accepted:true,duplicate:false,jobId:q.rows[0].id,status:"queued",researchOnly:true});
   }catch(e){return send(res,e.status??400,{error:e.message??"invalid_request"});}
  }
  if(req.method==="POST"&&url.pathname==="/v1/jobs/claim"){
   if(!secretOK(bearer(req),env.SILO_WORKER_TOKEN))return send(res,401,{error:"unauthorized"});
   await pool.query("UPDATE silo_jobs SET status='failed',updated_at=NOW(),last_error=COALESCE(last_error,'lease_expired_max_attempts') WHERE status='processing' AND lease_until<NOW() AND attempts>=max_attempts");
   try{const v=await body(req),workerId=String(v.workerId??"").trim();if(!workerId||workerId.length>100)return send(res,400,{error:"invalid_worker_id"});
    const q=await pool.query(`WITH candidate AS (SELECT id FROM silo_jobs WHERE attempts<max_attempts AND (status='queued' OR (status='processing' AND lease_until<NOW())) ORDER BY created_at FOR UPDATE SKIP LOCKED LIMIT 1)
      UPDATE silo_jobs j SET status='processing',attempts=j.attempts+1,worker_id=$1,lease_until=NOW()+($2::text||' milliseconds')::interval,updated_at=NOW()
      FROM candidate c WHERE j.id=c.id RETURNING j.id,j.job_type,j.payload,j.attempts,j.lease_until`,[workerId,LEASE_MS]);
    return q.rowCount?send(res,200,{job:q.rows[0],researchOnly:true}):send(res,204,null);
   }catch{return send(res,400,{error:"claim_failed"});}
  }
  const m=req.method==="POST"&&url.pathname.match(/^\/v1\/jobs\/(\d+)\/complete$/);
  if(m){if(!secretOK(bearer(req),env.SILO_WORKER_TOKEN))return send(res,401,{error:"unauthorized"});
   try{const v=await body(req),workerId=String(v.workerId??"").trim();if(!workerId||!v.result||typeof v.result!=="object")return send(res,400,{error:"invalid_completion"});
    const owned=await pool.query("SELECT payload FROM silo_jobs WHERE id=$1 AND worker_id=$2 AND status='processing'",[Number(m[1]),workerId]);
    if(!owned.rowCount)return send(res,409,{error:"job_not_owned_or_not_processing"});
    let enriched;
    try{enriched={...v.result,siloEvaluation:evaluateResearchResult(owned.rows[0].payload,v.result,now()),researchOnly:true};}
    catch(e){return send(res,422,{error:e.message??"silo_evaluation_failed"});}
    const q=await pool.query("UPDATE silo_jobs SET status='completed',result=$3::jsonb,completed_at=NOW(),updated_at=NOW(),lease_until=NULL WHERE id=$1 AND worker_id=$2 AND status='processing' RETURNING id",[Number(m[1]),workerId,JSON.stringify(enriched)]);
    return q.rowCount?send(res,200,{completed:true,jobId:q.rows[0].id,researchOnly:true}):send(res,409,{error:"job_not_owned_or_not_processing"});
   }catch{return send(res,400,{error:"completion_failed"});}
  }
  const resultMatch=req.method==="GET" && url.pathname.startsWith("/v1/jobs/") && /^\d+$/.test(url.pathname.slice("/v1/jobs/".length));
  if(resultMatch){if(!secretOK(bearer(req),env.SILO_INGEST_TOKEN))return send(res,401,{error:"unauthorized"});try{const q=await pool.query("SELECT id,status,result,attempts,created_at,completed_at FROM silo_jobs WHERE id=$1",[Number(url.pathname.slice("/v1/jobs/".length))]);return q.rowCount?send(res,200,{job:q.rows[0],researchOnly:true}):send(res,404,{error:"job_not_found"});}catch{return send(res,500,{error:"result_lookup_failed"});}}
  return send(res,404,{error:"not_found"});
 };
}
export async function createPool(env=process.env){
 if(!env.DATABASE_URL)throw Error("DATABASE_URL_required");
 const pool=new Pool({connectionString:env.DATABASE_URL,ssl:env.PGSSL==="disable"?false:{rejectUnauthorized:false},max:5});
 await pool.query(await readFile(new URL("./schema.sql",import.meta.url),"utf8"));return pool;
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 const pool=await createPool(),server=http.createServer(createHandler({pool})),port=Number(process.env.PORT??8080);
 server.listen(port,"0.0.0.0",()=>console.log("Al ver SILO API listening on "+port));
 const stop=async()=>{server.close();await pool.end();};process.on("SIGTERM",stop);process.on("SIGINT",stop);
}
