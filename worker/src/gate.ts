// Cổng từ chối không dùng LLM: g_pipeline.gate (điểm s1, sai địa phương, thiếu tên riêng).
import type { Env, Doc } from "./types.ts";
import { PROVINCES, OLD_TO_NEW, STOP_CAP } from "./consts.ts";
import { B0, B1, fold, words } from "./text.ts";
import { IN } from "./retrieve.ts";

const S1_HARD = 0.4, S1_LOW = 0.57;
const NAMENUM = new RegExp(`${B0}[A-ZĐ][\\p{L}\\p{N}_À-ỹ]*(?:\\s+[a-zà-ỹ]+)?\\s+\\d+${B1}`, "gu");
const DOCWORD = /^(Thông tư|Nghị định|Quyết định|Nghị quyết|Luật|Bộ luật|QĐ|NĐ|TT|NQ|Mẫu|Điều|Khoản|Phụ lục|Chỉ thị|Công văn|Kế hoạch|TNDN|Đường bộ)(?=\s)/;
let provinceRes: [string, RegExp][] | undefined;

export async function gate(env: Env, q: string, sel: string[], docs: Map<string, Doc>, s1: number): Promise<string> {
  if (s1 < S1_HARD) return `s1<${S1_HARD}`;
  provinceRes ??= [...PROVINCES, ...Object.keys(OLD_TO_NEW)].map((p) => [p, new RegExp(`${B0}${fold(p).replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}${B1}`, "u")]);
  const fq = fold(q);
  const qprov = new Set(provinceRes.filter(([, re]) => re.test(fq)).map(([p]) => OLD_TO_NEW[p] ?? p));
  const local = sel.map((k) => docs.get(k)!.province).filter((p) => p !== null) as string[];
  if (qprov.size && local.length && local.length === sel.length && !local.some((p) => p && qprov.has(OLD_TO_NEW[p] ?? p)))
    return `province ${[...qprov].sort().join(", ")} vs selected local docs ${local.join(", ")}`;
  if (s1 >= S1_LOW) return ""; // tên riêng chỉ quyết định ở vùng điểm thấp

  const anchors = new Set<string>();
  for (const m of q.matchAll(NAMENUM)) {
    let a = m[0].trim();
    if (STOP_CAP.has(a.split(/\s+/)[0])) a = a.split(/\s+/).slice(1).join(" ");
    const c = a.charAt(0);
    if (a.split(/\s+/).length >= 2 && c !== c.toLowerCase() && c === c.toUpperCase() && !DOCWORD.test(a) && !/năm \d{4}$/.test(a)) anchors.add(a);
  }
  const latin = words(q).filter((w) => /^[a-z]{4,}$/.test(w));
  if (latin.length) {
    const { results } = await env.DB.prepare("SELECT value AS w FROM json_each(?) WHERE value NOT IN (SELECT word FROM vocab)").bind(JSON.stringify(latin)).all<{ w: string }>();
    for (const r of results) anchors.add(r.w);
  }
  if (!anchors.size) return "";
  const list = [...anchors];
  const { results } = await env.DB.prepare(
    `SELECT a.key AS i FROM json_each(?) a WHERE NOT EXISTS (SELECT 1 FROM doc_folded f WHERE f.doc_id IN ${IN} AND instr(f.folded, a.value) > 0)`,
  ).bind(JSON.stringify(list.map(fold)), JSON.stringify(sel)).all<{ i: number }>();
  const miss = results.map((r) => list[r.i]).sort();
  return miss.length ? `anchor not in selected docs: ${miss.join(", ")} (s1=${s1.toFixed(3)})` : "";
}
