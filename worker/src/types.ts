// Phần tối thiểu của binding Cloudflare mà code dùng (để test local thay được bằng node:sqlite).
export interface Stmt { bind(...v: unknown[]): Stmt; all<T = Record<string, unknown>>(): Promise<{ results: T[] }> }
export interface DB { prepare(sql: string): Stmt; batch(s: Stmt[]): Promise<{ results: any[] }[]> }
export interface VectorIndex {
  query(v: number[], o: { topK: number; filter?: Record<string, unknown>; returnValues?: boolean; returnMetadata?: "none" }): Promise<{ matches: { id: string; score: number }[] }>;
}
export interface Env { DB: DB; VEC: VectorIndex; AI: { run(model: string, input: { text: string[] }): Promise<{ data: number[][] }> }; DEBUG?: string;
  OPENROUTER_API_KEY?: string; OPENROUTER_URL?: string; GEN_MODEL?: string; GEN_EFFORT?: string; JEV_MODEL?: string; DAILY_USD_CAP?: string;
  TURNSTILE_SECRET?: string; TURNSTILE_SITEKEY?: string; DAILY_IP_LIMIT?: string }

export interface Ref { doc_number: string; article: string; clause?: string; path: string; appendix?: string; section?: string }
export type Block = [Ref, string];
export interface Unit { doc: string; unit: string; ids: number[] } // ids: chunk trúng, theo thứ tự điểm
export interface Ranked { units: Unit[]; best: Map<string, number>; order: string[]; bmRank: Map<string, number>; s1: number }
export interface Doc { doc_id: string; so_hieu: string; header: string; full: string; chars: number; province: string | null; has_dieu: number; special: string; amend_ops: string }
