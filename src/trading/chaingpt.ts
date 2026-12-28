/**
 * ChainGPT AI Signal API adapter — Al ver v1.2
 *
 * Server-side only. Never import this module into browser/mobile bundles.
 * The API key must be supplied by a server secret manager/environment variable.
 * Results are research context only; they do not override Al ver's own engine
 * and must never trigger order execution.
 */

export type ChainGptSentiment = "bullish" | "bearish" | "neutral";

export interface ChainGptSignalQuery {
  apiKey: string;
  chain?: string[];
  sentiment?: ChainGptSentiment[];
  tag?: string[];
  from?: number;
  to?: number;
  limit?: number;
  offset?: number;
}

export interface ChainGptSignalRecord {
  id?: string;
  sentiment?: ChainGptSentiment;
  price?: number;
  marketCap?: number;
  volume24h?: number;
  priceChange1h?: number;
  title?: string;
  [key: string]: unknown;
}

export interface ChainGptSignalResponse {
  [key: string]: unknown;
}

/**
 * Fetch structured AI signals from ChainGPT.
 * Default request is capped at 10 records to control credit usage.
 */
export async function fetchChainGptSignals(
  query: ChainGptSignalQuery
): Promise<ChainGptSignalResponse> {
  if (!query.apiKey || !query.apiKey.trim()) {
    throw new Error("ChainGPT API key is required on the server");
  }

  const limit = Math.min(10, Math.max(1, Math.floor(query.limit ?? 10)));
  const offset = Math.max(0, Math.floor(query.offset ?? 0));

  const body: Record<string, unknown> = {};
  if (query.chain?.length) body.chain = query.chain;
  if (query.sentiment?.length) body.sentiment = query.sentiment;
  if (query.tag?.length) body.tag = query.tag;
  if (query.from !== undefined) body.from = query.from;
  if (query.to !== undefined) body.to = query.to;

  const response = await fetch(
    `https://api.chaingpt.org/ai-signal/details?limit=${limit}&offset=${offset}`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${query.apiKey}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify(body),
    }
  );

  if (!response.ok) {
    const detail = await response.text().catch(() => "");
    if (response.status === 401) throw new Error("ChainGPT rejected the API key (401)");
    if (response.status === 403) throw new Error("ChainGPT credits or permissions are insufficient (403)");
    throw new Error(`ChainGPT API request failed (${response.status}): ${detail.slice(0, 300)}`);
  }

  const result: unknown = await response.json();
  if (!result || typeof result !== "object") {
    throw new Error("ChainGPT returned an invalid response");
  }
  return result as ChainGptSignalResponse;
}
