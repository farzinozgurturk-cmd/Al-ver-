/**
 * Al ver v1.9 — minimal server-side API guard.
 * In-memory rate limits/idempotency are single-process only; production must use Redis.
 */
export interface GatewayRequest { authorization?:string; clientId:string; idempotencyKey?:string; now:number; }
export interface GatewayPolicy { bearerSecret:string; windowMs:number; maxRequests:number; }
export class ApiGatewayGuard {
  private requests=new Map<string,number[]>();
  private idempotency=new Map<string,number>();
  constructor(private readonly policy:GatewayPolicy) {
    if(policy.bearerSecret.length<32||policy.windowMs<1000||policy.maxRequests<1) throw new Error("Weak or invalid API gateway policy");
  }
  authorize(req:GatewayRequest):{allowed:boolean;reason?:string} {
    if(!req.clientId.trim()||!Number.isFinite(req.now)||req.now<=0) return {allowed:false,reason:"invalid_request"};
    if(req.authorization!=="Bearer "+this.policy.bearerSecret) return {allowed:false,reason:"unauthorized"};
    const prior=this.requests.get(req.clientId)??[];
    const recent=prior.filter(t=>req.now-t<this.policy.windowMs);
    if(recent.length>=this.policy.maxRequests) return {allowed:false,reason:"rate_limited"};
    if(req.idempotencyKey){
      const key=req.clientId+":"+req.idempotencyKey, expires=this.idempotency.get(key);
      if(expires!==undefined&&expires>req.now) return {allowed:false,reason:"duplicate_request"};
      this.idempotency.set(key,req.now+this.policy.windowMs);
    }
    recent.push(req.now); this.requests.set(req.clientId,recent);
    for(const [k,v] of this.idempotency) if(v<=req.now)this.idempotency.delete(k);
    return {allowed:true};
  }
}
