// Xếp hạng và chọn văn bản: h_core.rank + select_docs (M2-A-final), BM25 thay bằng FTS5.
import type { Env, Ranked, Unit } from "./types.ts";
import { ftsQuery } from "./text.ts";

export const TOPK = 100; // trần của Vectorize khi không trả metadata/values
const DELTA = 0.04, DELTA_REL = 0.12, NDOC = 3, MAXDOCS = 4;
export const IN = "(SELECT value FROM json_each(?))";

export async function rank(env: Env, q: string, qv: number[], found: string[]): Promise<Ranked> {
  const match = ftsQuery(q) || '""';
  const bmSql = `SELECT doc_id FROM chunks_fts WHERE chunks_fts MATCH ?${found.length ? ` AND doc_id IN ${IN}` : ""} ORDER BY bm25(chunks_fts), rowid LIMIT 100`;
  const [dense, bm] = await Promise.all([
    env.VEC.query(qv, { topK: TOPK, returnMetadata: "none", ...(found.length ? { filter: { doc: { $in: found } } } : {}) }),
    env.DB.prepare(bmSql).bind(...(found.length ? [match, JSON.stringify(found)] : [match])).all<{ doc_id: string }>(),
  ]);
  const { results } = await env.DB.prepare(`SELECT chunk_id, doc_id, unit FROM chunks WHERE chunk_id IN ${IN}`)
    .bind(JSON.stringify(dense.matches.map((m) => Number(m.id)))).all<{ chunk_id: number; doc_id: string; unit: string }>();
  const info = new Map(results.map((r) => [r.chunk_id, r]));

  const best = new Map<string, number>(), units: Unit[] = [], byKey = new Map<string, Unit>();
  for (const m of dense.matches) {
    const id = Number(m.id), c = info.get(id);
    if (!c) continue; // vector cũ chưa kịp xóa
    if (!best.has(c.doc_id)) best.set(c.doc_id, m.score);
    const key = `${c.doc_id}\u0000${c.unit}`;
    let u = byKey.get(key);
    if (!u) { u = { doc: c.doc_id, unit: c.unit, ids: [] }; byKey.set(key, u); units.push(u); }
    u.ids.push(id);
  }
  const bmRank = new Map<string, number>();
  for (const r of bm.results) if (!bmRank.has(r.doc_id)) bmRank.set(r.doc_id, bmRank.size);

  const fused = new Map<string, number>(); // RRF: thứ tự chèn giữ thế hòa giống Python
  const add = (k: string, r: number) => fused.set(k, (fused.get(k) ?? 0) + 1 / (60 + r));
  [...best.keys()].sort((a, b) => best.get(b)! - best.get(a)!).forEach(add);
  for (const [k, r] of bmRank) add(k, r);
  const order = [...fused.keys()].sort((a, b) => fused.get(b)! - fused.get(a)!);
  return { units, best, order, bmRank, s1: best.size ? Math.max(...best.values()) : 0 };
}

export async function foundDocs(env: Env, numbers: string[]): Promise<string[]> {
  if (!numbers.length) return [];
  const { results } = await env.DB.prepare(`SELECT doc_id FROM documents WHERE doc_id IN ${IN}`).bind(JSON.stringify(numbers)).all<{ doc_id: string }>();
  return results.map((r) => r.doc_id);
}

export async function selectDocs(env: Env, r: Ranked): Promise<string[]> {
  const { best, order, bmRank, s1 } = r;
  const sel = order.slice(0, 1).concat(order.slice(1, NDOC).filter((k) => (best.get(k) ?? 0) >= s1 - DELTA || (bmRank.get(k) ?? 99) < 2));
  const j = JSON.stringify(sel);
  const { results } = await env.DB.prepare(
    `SELECT m.doc_id AS a, m.obj_id AS b FROM doc_mentions m JOIN documents d ON d.doc_id = m.obj_id WHERE m.doc_id IN ${IN} OR m.obj_id IN ${IN}`,
  ).bind(j, j).all<{ a: string; b: string }>();
  const out = sel.slice();
  for (const k of sel) {
    const linked = new Set<string>();
    for (const e of results) { if (e.a === k) linked.add(e.b); if (e.b === k) linked.add(e.a); }
    for (const o of [...linked].sort()) if (!out.includes(o) && best.has(o) && best.get(o)! >= s1 - DELTA_REL) out.push(o);
  }
  return out.slice(0, MAXDOCS);
}
