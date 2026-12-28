/**
 * Al ver v1.9 — health and operational metrics primitives.
 * A production exporter (Prometheus/OpenTelemetry) must consume these snapshots.
 */
export interface ComponentHealth { name:string; status:"healthy"|"degraded"|"down"; checkedAt:number; latencyMs?:number; detail?:string; }
export interface RuntimeMetrics { cyclesStarted:number; cyclesSucceeded:number; cyclesFailed:number; lastCycleAt:number|null; lastError?:string; }
export class RuntimeMonitor {
  private metrics:RuntimeMetrics={cyclesStarted:0,cyclesSucceeded:0,cyclesFailed:0,lastCycleAt:null};
  private health=new Map<string,ComponentHealth>();
  recordCycle(ok:boolean,at:number,error?:string):void {
    this.metrics.cyclesStarted++; this.metrics.lastCycleAt=at;
    if(ok)this.metrics.cyclesSucceeded++;else{this.metrics.cyclesFailed++;this.metrics.lastError=error??"unknown_error";}
  }
  setHealth(item:ComponentHealth):void { if(!item.name.trim()||!Number.isFinite(item.checkedAt))throw new Error("Invalid health record");this.health.set(item.name,{...item}); }
  snapshot(){return {metrics:{...this.metrics},components:[...this.health.values()].map(x=>({...x})),
    overall:this.health.size===0?"unknown" as const:[...this.health.values()].some(x=>x.status==="down")?"down" as const:
      [...this.health.values()].some(x=>x.status==="degraded")?"degraded" as const:"healthy" as const};}
}
