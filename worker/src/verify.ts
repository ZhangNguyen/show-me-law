// Kiểm trích dẫn: h_core.verify2 (VERIFY v3, QUOTE v2) + support_refs. Nhãn lấy từ node của cây, không tin LLM.
import type { Env, Block, Ref, Doc } from "./types.ts";
import { flat, normNum } from "./text.ts";
import { nodeRef, type Node } from "./context.ts";
import { IN } from "./retrieve.ts";

export interface Claim { block?: unknown; quote?: unknown; clause?: unknown }
export interface LlmJson { answer?: string; claims?: Claim[]; insufficient?: unknown }
export type Cite = Partial<Ref> & { row?: string };
export interface Quote { quote: string; ref: Cite } // đoạn đã khớp nguyên văn, kèm nhãn lấy từ cây

const ELLIPSIS = /\s*(?:\[\s*(?:\.\.\.|…)\s*\]|\.\.\.|…|;\s+)\s*/;
const quoteSegs = (q: string): string[] => q.split(ELLIPSIS).map((p) => flat(p).replace(/^[ ;.,]+|[ ;.,]+$/g, "")).filter((s) => s.length >= 8);

function inOrder(segs: string[], text: string): boolean {
  let pos = 0;
  for (const s of segs) {
    const i = text.indexOf(s, pos);
    if (i < 0) return false;
    pos = i + s.length;
  }
  return true;
}

function clauseOf(text: string, quote: string): string {
  const fq = flat(quote).slice(0, 60);
  let last = "";
  for (const line of text.split("\n")) {
    const m = /^(\d+)\.\s/.exec(line);
    if (m) last = `Khoản ${m[1]}`;
    if (fq && flat(line).includes(fq)) return last;
  }
  return "";
}

type NodeRow = Node & { doc_id: string; flat: string };
const origCase = (s: string, text: string) => {
  const i = text.toLowerCase().indexOf(s.toLowerCase());
  return i >= 0 ? text.slice(i, i + s.length) : s;
};

/** json của LLM -> trích dẫn đã kiểm. docs: các văn bản đã đọc (để biết số hiệu -> doc_id). */
export async function verify(env: Env, js: LlmJson, blocks: Block[]): Promise<{ cites: Cite[]; bad: number; quotes: Quote[] }> {
  let bad = 0;
  const ok: { r: Ref; text: string; segs: string[]; claim: Claim }[] = [];
  for (const c of Array.isArray(js.claims) ? js.claims : []) {
    const m = /^B?(\d+)/.exec(String(c?.block ?? ""));
    if (!m || Number(m[1]) >= blocks.length) { bad++; continue; }
    const [r, t] = blocks[Number(m[1])];
    const segs = quoteSegs(String(c.quote ?? ""));
    const bf = flat(t);
    if (!segs.length || !(inOrder(segs, bf) || inOrder(segs.map((s) => s.toLowerCase()), bf.toLowerCase()))) { bad++; continue; }
    ok.push({ r, text: bf, segs, claim: c });
  }
  if (!ok.length) return { cites: [], bad, quotes: [] };

  // node chứa đoạn đầu của quote (SQL lọc sơ, JS kiểm thứ tự các đoạn)
  const want = ok.map((x) => [normNum(x.r.doc_number), x.segs[0].toLowerCase()]);
  const { results } = await env.DB.prepare(
    "SELECT j.key AS i, n.node_id, n.doc_id, n.kind, n.article, n.path, n.label, n.flat FROM json_each(?) j JOIN nodes n " +
    "ON n.doc_id = json_extract(j.value, '$[0]') AND n.kind IN ('dieu','appendix','section','prose','footnote') AND instr(n.flat, json_extract(j.value, '$[1]')) > 0 ORDER BY n.doc_id, n.ord",
  ).bind(JSON.stringify(want)).all<NodeRow & { i: number }>();
  const picked = ok.map((x, i) => {
    const mine = results.filter((n) => n.i === i);
    const lo = x.segs.map((s) => s.toLowerCase());
    const all = mine.filter((n) => inOrder(lo, n.flat));
    const c = all.length ? all : mine;
    const bl = x.text.toLowerCase();
    return (x.r.article && c.find((n) => n.article === x.r.article)) || c.find((n) => bl.includes(n.flat.slice(0, 300))) || c[0];
  });
  const ids = picked.filter(Boolean).map((n) => n!.node_id);
  const detail = new Map<number, { text: string; rows: string | null; has_dieu: number; so_hieu: string }>();
  if (ids.length) {
    const d = await env.DB.prepare(`SELECT n.node_id, n.text, n.rows, d.has_dieu, d.so_hieu FROM nodes n JOIN documents d ON d.doc_id = n.doc_id WHERE n.node_id IN ${IN}`)
      .bind(JSON.stringify(ids)).all<{ node_id: number; text: string; rows: string | null; has_dieu: number; so_hieu: string }>();
    for (const x of d.results) detail.set(x.node_id, x);
  }

  const cites = new Map<string, Cite>();
  const quotes: Quote[] = [];
  ok.forEach((x, i) => {
    const n = picked[i];
    let cr: Cite;
    if (n) {
      const d = detail.get(n.node_id)!;
      const seg = origCase(x.segs[0], flat(d.text));
      cr = nodeRef(d as unknown as Doc, n);
      cr.clause = n.kind === "dieu" ? clauseOf(d.text, seg) : "";
      const rows: { stt?: string; text: string }[] = d.rows ? JSON.parse(d.rows) : [];
      const row = rows.find((w) => w.stt && flat(w.text).includes(seg));
      if (row) cr.row = `STT ${row.stt}`;
    } else {
      const { clause: _drop, ...rest } = x.r;
      const lc = String(x.claim.clause ?? "");
      cr = { ...rest, clause: /^Khoản \d+$/.test(lc) ? lc : "" };
    }
    cites.set(JSON.stringify(Object.keys(cr).sort().map((k) => [k, (cr as any)[k]])), cr);
    quotes.push({ quote: String(x.claim.quote), ref: cr });
  });
  return { cites: [...cites.values()], bad, quotes };
}

// căn cứ phụ: Điều hiệu lực của văn bản đã đọc (không do LLM chọn)
export async function supportRefs(env: Env, sel: string[], docs: Map<string, Doc>): Promise<Ref[]> {
  const last = sel.map((k) => ({ k, id: (JSON.parse(docs.get(k)!.special) as number[]).at(-1) })).filter((x) => x.id !== undefined);
  if (!last.length) return [];
  const { results } = await env.DB.prepare(`SELECT node_id, article, substr(text, 1, instr(text || char(10), char(10)) - 1) AS head FROM nodes WHERE node_id IN ${IN}`)
    .bind(JSON.stringify(last.map((x) => x.id))).all<{ node_id: number; article: string; head: string }>();
  const byId = new Map(results.map((n) => [n.node_id, n]));
  return last.flatMap((x) => {
    const n = byId.get(x.id!)!;
    return /hiệu lực|thi hành/i.test(n.head) ? [{ doc_number: docs.get(x.k)!.so_hieu, article: n.article, clause: "", path: "hiệu lực" }] : [];
  });
}

// llm.parse_json (robust): {…} ngoài cùng; nếu có rác phía sau thì lấy đối tượng đầu tiên
export function parseJson(txt: string): LlmJson | null {
  const a = txt.indexOf("{"), b = txt.lastIndexOf("}");
  if (a < 0 || b < a) return null;
  try { return JSON.parse(txt.slice(a, b + 1)); } catch { /* thử đối tượng đầu tiên */ }
  let depth = 0, str = false, esc = false;
  for (let i = a; i <= b; i++) {
    const c = txt[i];
    if (str) { if (esc) esc = false; else if (c === "\\") esc = true; else if (c === '"') str = false; continue; }
    if (c === '"') str = true;
    else if (c === "{") depth++;
    else if (c === "}" && --depth === 0) { try { return JSON.parse(txt.slice(a, i + 1)); } catch { return null; } }
  }
  return null;
}
