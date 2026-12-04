// Ghép ngữ cảnh: h_core.assemble + slice_pick (lượt 1, và lượt 2 với TOP1/TOPN lớn hơn) + final_core.expand.
import type { Env, Block, Ref, Unit, Ranked, Doc, Stmt } from "./types.ts";
import { ftsQuery, normNum } from "./text.ts";
import { IN } from "./retrieve.ts";

const SHORT = 12000, HEADER_CAP = 800, SPECIAL_CAP = 1500, SLICE_CAP = 1500, UNIT_CAP = 6000, PICK_SL = 2, EXPAND_CAP = 9000, EXPAND_DOCS = 5, DELTA = 0.04;
export const PASS1 = { top1: 5, topn: 1 };
export const PASS2 = { top1: 20, topn: 5 };

const key = (doc: string, unit: string) => `${doc}\u0000${unit}`;
const ref = (d: Doc, path = "", article = ""): Ref => ({ doc_number: d.so_hieu, article, clause: "", path });
const unitRef = (d: Doc, unit: string): Ref => ref(d, "", unit.startsWith("#") || !d.has_dieu ? "" : unit);

export interface Node { node_id: number; kind: string; article: string; path: string; label: string }
export function nodeRef(d: Doc, n: Node): Ref {
  const r = ref(d, n.path, n.article);
  const parts = (n.path || "").split("›").map((x) => x.trim());
  if ((n.kind === "appendix" || n.kind === "section") && parts[0]) {
    r.appendix = parts[0];
    if (parts.length > 1) r.section = parts.slice(1).join(" › ");
  }
  if (n.kind === "prose" || !n.article || !d.has_dieu) { r.article = ""; r.section = n.path || n.label; }
  return r;
}

export async function loadDocs(env: Env, ids: string[]): Promise<Map<string, Doc>> {
  const { results } = await env.DB.prepare(
    `SELECT doc_id, so_hieu, header, full, chars, province, has_dieu, special, amend_ops FROM documents WHERE doc_id IN ${IN}`,
  ).bind(JSON.stringify(ids)).all<Doc>();
  return new Map(results.map((d) => [d.doc_id, d]));
}

// văn bản của từng chunk thuộc các unit cần đọc, theo thứ tự trong văn bản
async function loadUnits(env: Env, want: Unit[]): Promise<Map<string, { id: number; text: string }[]>> {
  const out = new Map<string, { id: number; text: string }[]>();
  if (!want.length) return out;
  const { results } = await env.DB.prepare(
    "SELECT c.chunk_id, c.doc_id, c.unit, c.text FROM json_each(?) j JOIN chunks c ON c.doc_id = json_extract(j.value, '$[0]') AND c.unit = json_extract(j.value, '$[1]') ORDER BY c.chunk_id",
  ).bind(JSON.stringify(want.map((u) => [u.doc, u.unit]))).all<{ chunk_id: number; doc_id: string; unit: string; text: string }>();
  for (const r of results) {
    const k = key(r.doc_id, r.unit);
    if (!out.has(k)) out.set(k, []);
    const list = out.get(k)!;
    if (!list.some((x) => x.id === r.chunk_id)) list.push({ id: r.chunk_id, text: r.text });
  }
  return out;
}

// exp9_context.ranked_text: chunk trúng trước, rồi các chunk còn lại của Điều
function rankedText(u: Unit, chunks: { id: number; text: string }[]): string {
  const byId = new Map(chunks.map((c) => [c.id, c.text]));
  const ids = u.ids.concat(chunks.map((c) => c.id).filter((i) => !u.ids.includes(i)));
  const out: string[] = [];
  let n = 0;
  for (const i of ids) {
    const t = byId.get(i)!, nl = t.indexOf("\n"), body = nl < 0 ? t : t.slice(nl + 1);
    if (n + body.length > UNIT_CAP && out.length) break;
    out.push(body.slice(0, UNIT_CAP));
    n += body.length;
  }
  return out.join("\n");
}

export async function assemble(env: Env, q: string, r: Ranked, sel: string[], docs: Map<string, Doc>, cfg: { top1: number; topn: number }): Promise<Block[]> {
  const j = JSON.stringify(sel);
  const long = sel.filter((k) => docs.get(k)!.chars > SHORT);
  const picked = new Map<string, Unit[]>(long.map((k) => [k, r.units.filter((u) => u.doc === k).slice(0, sel.indexOf(k) === 0 ? cfg.top1 : cfg.topn)]));

  const existing = new Map<string, Set<string>>(), xrefs = new Map<string, Unit[]>(), foot = new Map<string, Map<string, string>>();
  const special = new Map<number, Node & { text: string }>(), slices = new Map<string, Block[]>();
  if (long.length) {
    const lj = JSON.stringify(long);
    const heads = long.flatMap((k) => picked.get(k)!.slice(0, 3));
    const hj = JSON.stringify(heads.map((u) => [u.doc, u.unit]));
    const firsts = long.map((k) => picked.get(k)![0]).filter((u) => u && !u.unit.startsWith("#"));
    const fj = JSON.stringify(firsts.map((u) => [u.doc, u.unit]));
    const specialIds = long.flatMap((k) => JSON.parse(docs.get(k)!.special) as number[]);
    const match = ftsQuery(q) || '""';
    const stmts: Stmt[] = [
      env.DB.prepare(`SELECT DISTINCT doc_id, unit FROM chunks WHERE doc_id IN ${IN}`).bind(lj),
      env.DB.prepare("SELECT l.doc_id, l.src_unit, l.dst_dieu, l.ord FROM json_each(?) j JOIN links l ON l.doc_id = json_extract(j.value, '$[0]') AND l.src_unit = json_extract(j.value, '$[1]') WHERE l.internal = 1 ORDER BY l.ord").bind(hj),
      env.DB.prepare("SELECT l.doc_id, l.dst_dieu, l.src_unit, MIN(c.ord) AS o FROM json_each(?) j JOIN links l ON l.doc_id = json_extract(j.value, '$[0]') AND l.dst_dieu = json_extract(j.value, '$[1]') JOIN chunks c ON c.doc_id = l.doc_id AND c.unit = l.src_unit GROUP BY l.doc_id, l.dst_dieu, l.src_unit ORDER BY o").bind(fj),
      env.DB.prepare(`SELECT doc_id, num, line FROM footnotes WHERE doc_id IN ${IN}`).bind(lj),
      env.DB.prepare(`SELECT node_id, kind, article, path, label, substr(text, 1, ${SPECIAL_CAP}) AS text FROM nodes WHERE node_id IN ${IN}`).bind(JSON.stringify(specialIds)),
      ...long.map((k) => env.DB.prepare(
        "SELECT s.text, n.node_id, n.kind, n.article, n.path, n.label, substr(n.text, 1, 400) AS head FROM slices_fts JOIN slices s ON s.slice_id = slices_fts.rowid JOIN nodes n ON n.node_id = s.node_id WHERE slices_fts MATCH ? AND slices_fts.doc_id = ? ORDER BY bm25(slices_fts), slices_fts.rowid LIMIT ?",
      ).bind(match, k, PICK_SL)),
    ];
    const [units, fwd, back, notes, spec, ...sl] = await env.DB.batch(stmts);
    for (const x of units.results) { if (!existing.has(x.doc_id)) existing.set(x.doc_id, new Set()); existing.get(x.doc_id)!.add(x.unit); }
    for (const x of notes.results) { if (!foot.has(x.doc_id)) foot.set(x.doc_id, new Map()); foot.get(x.doc_id)!.set(x.num, x.line); }
    for (const x of spec.results) special.set(x.node_id, x);
    long.forEach((k, i) => slices.set(k, sl[i].results.map((x) => [nodeRef(docs.get(k)!, x), `${x.head.split("\n")[0].slice(0, 300)}\n${x.text}`.slice(0, SLICE_CAP)] as Block)));
    // g_pipeline.xref_units: Điều được 3 Điều đầu dẫn tới, rồi Điều dẫn ngược về Điều đầu; tối đa 3
    for (const k of long) {
      const du = picked.get(k)!, top = du.slice(0, 3);
      const extra: string[] = [];
      for (const u of top) for (const e of fwd.results) if (e.doc_id === k && e.src_unit === u.unit) extra.push(e.dst_dieu);
      if (top.length && !top[0].unit.startsWith("#")) for (const e of back.results) if (e.doc_id === k && e.dst_dieu === top[0].unit) extra.push(e.src_unit);
      const names = [...new Set(extra)].filter((x) => existing.get(k)?.has(x) && !du.some((u) => u.unit === x)).slice(0, 3);
      xrefs.set(k, names.map((n) => r.units.find((u) => u.doc === k && u.unit === n) ?? { doc: k, unit: n, ids: [] }));
    }
  }
  const texts = await loadUnits(env, long.flatMap((k) => picked.get(k)!.concat(xrefs.get(k) ?? [])));

  const blocks: Block[] = [], seen = new Set<string>();
  for (const k of sel) {
    const d = docs.get(k)!;
    if (d.chars <= SHORT) { blocks.push([ref(d, "toàn văn"), d.full]); continue; }
    blocks.push([ref(d, "phần đầu"), d.header.slice(0, HEADER_CAP)]);
    for (const id of JSON.parse(d.special) as number[]) { const n = special.get(id)!; blocks.push([nodeRef(d, n), n.text]); }
    for (const u of picked.get(k)!.concat(xrefs.get(k) ?? [])) {
      const uk = key(u.doc, u.unit);
      if (seen.has(uk)) continue;
      seen.add(uk);
      blocks.push([unitRef(d, u.unit), rankedText(u, texts.get(uk) ?? [])]);
    }
    const notes = foot.get(k);
    if (notes) {
      const marks = [...new Set([...blocks.map((b) => b[1]).join("\n").matchAll(/\[(\d+)\]/g)].map((m) => m[1]))].sort();
      const lines = marks.filter((m) => notes.has(m)).map((m) => notes.get(m)!);
      if (lines.length) blocks.push([ref(d, "chú thích VBHN"), lines.join("\n")]);
    }
  }
  for (const k of sel) { const d = docs.get(k)!; if (d.amend_ops) blocks.push([ref(d, "thao tác sửa đổi"), d.amend_ops]); }
  for (const k of long) blocks.push(...slices.get(k)!);
  return blocks;
}

// final_core.expand: mỗi vế câu hỏi thêm văn bản đầu bảng (nếu sát điểm) và 2 Điều đầu chưa có; tối đa 9000 ký tự
export async function expand(env: Env, sel: string[], docs: Map<string, Doc>, blocks: Block[], ranks: Ranked[]): Promise<void> {
  sel = sel.slice();
  let used = 0;
  const have = new Set(blocks.map(([r]) => key(normNum(r.doc_number), r.article)));
  const full = new Set(blocks.filter(([r]) => r.path === "toàn văn").map(([r]) => normNum(r.doc_number)));
  const add = (r: Ref, t: string) => {
    if (used + t.length > EXPAND_CAP) return false;
    blocks.push([r, t]);
    used += t.length;
    return true;
  };
  for (const r of ranks) {
    const top = r.order[0];
    if (top && !sel.includes(top) && sel.length < EXPAND_DOCS && (r.best.get(top) ?? 0) >= r.s1 - DELTA) {
      sel.push(top);
      if (!docs.has(top)) for (const [k, d] of await loadDocs(env, [top])) docs.set(k, d);
      const d = docs.get(top)!;
      if (d.chars <= SHORT) { if (add(ref(d, "toàn văn"), d.full)) full.add(top); }
      else add(ref(d, "phần đầu"), d.header.slice(0, HEADER_CAP));
    }
    const us = r.units.filter((u) => sel.includes(u.doc) && !full.has(u.doc)).slice(0, 2);
    const todo = us.filter((u) => !have.has(key(u.doc, unitRef(docs.get(u.doc)!, u.unit).article)));
    const texts = await loadUnits(env, todo);
    for (const u of todo) {
      const rf = unitRef(docs.get(u.doc)!, u.unit);
      if (have.has(key(u.doc, rf.article))) continue;
      if (add(rf, rankedText(u, texts.get(key(u.doc, u.unit)) ?? []))) have.add(key(u.doc, rf.article));
    }
  }
}
