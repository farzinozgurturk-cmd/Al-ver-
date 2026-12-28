/**
 * Server-side ChainGPT -> SILO execution path.
 * The caller must provide the API key from a server secret manager.
 * This module must never be bundled into a browser/mobile client.
 */
import { fetchChainGptSignals } from "./chaingpt";
import { normalizeChainGptForSilo } from "./chaingpt-normalizer";
import { coordinateSilo, type SiloInput, type SiloResult } from "./silo";

export interface ChainGptSiloOptions {
  apiKey: string;
  maxSignalAgeMs?: number;
}
export interface ChainGptSiloRun {
  result: SiloResult;
  chainGpt: {
    status: "used" | "no_matching_fresh_signal" | "unavailable" | "not_applicable";
    signalsAccepted: number;
    warning?: string;
  };
}
export async function coordinateSiloWithChainGpt(
  input: SiloInput,
  options: ChainGptSiloOptions
): Promise<ChainGptSiloRun> {
  if (input.marketClass !== "crypto") {
    return {
      result: coordinateSilo(input),
      chainGpt: { status: "not_applicable", signalsAccepted: 0,
        warning: "ChainGPT AI Signal API is crypto-focused; no Forex sentiment was injected." }
    };
  }
  try {
    const response = await fetchChainGptSignals({ apiKey: options.apiKey, limit: 10 });
    const normalized = normalizeChainGptForSilo(response, {
      symbol: input.symbol, marketClass: input.marketClass, now: input.now,
      maxAgeMs: options.maxSignalAgeMs
    });
    const result = coordinateSilo({
      ...input,
      externalOpinions: [...(input.externalOpinions ?? []), ...normalized]
    });
    return {
      result,
      chainGpt: {
        status: normalized.length ? "used" : "no_matching_fresh_signal",
        signalsAccepted: normalized.length,
        ...(normalized.length ? {} : { warning: "No fresh ChainGPT signal matched this exact crypto symbol; SILO evaluated without it." })
      }
    };
  } catch (error) {
    const result = coordinateSilo(input);
    const warning = error instanceof Error ? error.message : "Unknown ChainGPT API error";
    result.warnings.push("ChainGPT unavailable; SILO evaluated without its opinion: " + warning);
    return { result, chainGpt: { status: "unavailable", signalsAccepted: 0, warning } };
  }
}
