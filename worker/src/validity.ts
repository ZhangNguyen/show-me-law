// M5: cảnh báo hiệu lực từ bảng relations (ingest/relations.py). Chỉ biết điều được ghi trong các văn bản có trong kho,
// nên không bao giờ kết luận một văn bản "còn hiệu lực".
import type { Env } from "./types.ts";
import type { Cite } from "./verify.ts";
import { docNumbers, normNum } from "./text.ts";

export interface Notice {
  kind: "repealed" | "amended"; // repealed: số hiệu trong câu hỏi bị văn bản `by` bãi bỏ/thay thế; amended: Điều được trích đã sửa theo `target`
  by: string; target: string; type: string; scope: string; article: string; source: string;
}
interface Row { so_hieu: string; type: string; obj_label: string; node: string; scope: string; src: string }
const MAX = 6;
const SELECT = "SELECT d.so_hieu, r.type, r.obj_label, r.node, r.scope, r.src FROM relations r JOIN documents d ON d.doc_id = r.subj";

// Tối đa 2 câu SQL. Lỗi (ví dụ chưa nạp bảng) thì trả rỗng: cảnh báo không được làm hỏng câu trả lời.
export async function notices(env: Env, q: string, cites: Cite[]): Promise<Notice[]> {
  const out: Notice[] = [];
  const add = (kind: Notice["kind"], r: Row) => out.push({ kind, by: r.so_hieu, target: r.obj_label, type: r.type, scope: r.scope, article: r.node, source: r.src });
  try {
    const nums = docNumbers(q).slice(0, 5);
    if (nums.length) {
      const sql = `${SELECT} WHERE r.obj IN (${nums.map(() => "?").join(",")}) AND r.type IN ('repeals','replaces') ORDER BY r.scope DESC LIMIT ${MAX}`;
      for (const r of (await env.DB.prepare(sql).bind(...nums).all<Row>()).results) add("repealed", r);
    }
    // chú thích sửa đổi chỉ có ở văn bản hợp nhất
    const cited = [...new Map(cites.filter((c) => c.doc_number?.includes("VBHN") && c.article).map((c) => [`${c.doc_number}|${c.article}`, c])).values()].slice(0, 5);
    if (cited.length) {
      const sql = `${SELECT} WHERE r.type IN ('amended_by','repealed_by') AND (${cited.map(() => "(r.subj = ? AND r.node = ?)").join(" OR ")}) LIMIT ${MAX}`;
      for (const r of (await env.DB.prepare(sql).bind(...cited.flatMap((c) => [normNum(c.doc_number!), c.article!])).all<Row>()).results) add("amended", r);
    }
  } catch (e) { console.error("relations:", e); }
  return out;
}

// Danh sách văn bản mà một văn bản trong kho bãi bỏ/thay thế (cho trang đọc).
export async function repealsOf(env: Env, docId: string): Promise<{ target: string; type: string; scope: string; source: string }[]> {
  try {
    const sql = "SELECT obj_label AS target, type, scope, src AS source FROM relations WHERE subj = ? AND type IN ('repeals','replaces') LIMIT 60";
    return (await env.DB.prepare(sql).bind(docId).all<{ target: string; type: string; scope: string; source: string }>()).results;
  } catch (e) { console.error("relations:", e); return []; }
}
