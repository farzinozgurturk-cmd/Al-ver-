/**
 * Al ver v1.9 — non-overlapping 24/7 research-cycle scheduler.
 * Runs analysis callbacks only. It never places orders or changes risk settings.
 */
export interface AutomationHandle { stop(): void; isRunning(): boolean; }
export function startResearchScheduler(
  runCycle: (signal: AbortSignal) => Promise<void>,
  options: { intervalMs: number; onError?: (error: unknown) => void }
): AutomationHandle {
  if (!Number.isFinite(options.intervalMs) || options.intervalMs < 1000) throw new Error("Scheduler interval must be at least one second");
  let running=false, stopped=false, controller: AbortController | undefined;
  const execute=async () => {
    if (stopped || running) return;
    running=true; controller=new AbortController();
    try { await runCycle(controller.signal); }
    catch (error) { options.onError?.(error); }
    finally { running=false; controller=undefined; }
  };
  const timer=setInterval(() => { void execute(); }, options.intervalMs);
  void execute();
  return {
    stop() { stopped=true; clearInterval(timer); controller?.abort(); },
    isRunning() { return running && !stopped; }
  };
}
