/**
 * Al ver v1.9 — persistence/cache ports.
 * Implement these interfaces with PostgreSQL and Redis drivers on the server.
 * No database credentials or client libraries are included in this shared module.
 */
export interface StoredDecision { id:string; market:"forex"|"crypto"; symbol:string; evaluatedAt:number; payload:unknown; }
export interface StoredTradeOutcome { id:string; strategyId:string; market:"forex"|"crypto"; closedAt:number; netR:number; payload:unknown; }
export interface DecisionRepository { appendDecision(value:StoredDecision):Promise<void>; listDecisions(input:{market?:"forex"|"crypto";since?:number;limit:number}):Promise<StoredDecision[]>; }
export interface TradeOutcomeRepository { appendOutcome(value:StoredTradeOutcome):Promise<void>; listOutcomes(input:{market?:"forex"|"crypto";strategyId?:string;since?:number;limit:number}):Promise<StoredTradeOutcome[]>; }
export interface CachePort { get<T>(key:string):Promise<T|undefined>; set<T>(key:string,value:T,ttlMs:number):Promise<void>; delete(key:string):Promise<void>; }
