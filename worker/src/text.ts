// Xử lý chữ giống hệt bản Python. Không có ký tự ngoài BMP trong kho, nên độ dài chuỗi JS = Python.
const W = "[\\p{L}\\p{N}_]"; // \w của Python
export const B0 = `(?<!${W})`; // \b trước từ
export const B1 = `(?!${W})`; // \b sau từ

export const words = (s: string): string[] => s.match(/[\p{L}\p{N}_]+/gu) ?? [];

// exp1_bm25.toks: âm tiết + cặp âm tiết (giống lúc nạp chỉ mục)
export function toks(s: string): string[] {
  const w = words(s.normalize("NFC").toLowerCase());
  const out = w.slice();
  for (let i = 0; i + 1 < w.length; i++) out.push(w[i] + "_" + w[i + 1]);
  return out;
}
export const ftsQuery = (q: string): string => [...new Set(toks(q))].map((t) => `"${t}"`).join(" OR ");

const CYR = new Map([..."САВЕНКМОРТХсаеорх"].map((c, i) => [c, "CABEHKMOPTXcaeopx"[i]]));
export const normNum = (s: string): string =>
  [...s.normalize("NFC")].map((c) => CYR.get(c) ?? c).join("").toUpperCase().replaceAll("Đ", "D").replace(/\s+/g, "");

const NUM_RE = /(\d+)\s*\/\s*(?:(\d{4})\s*\/\s*)?([A-ZĐa-zđСТ]+(?:\s*-\s*[A-ZĐa-zđ0-9СТ]+)+)/g;
export const docNumbers = (q: string): string[] => [...new Set([...q.matchAll(NUM_RE)].map((m) => normNum(m[0])))];

export const norm = (s: string): string => s.normalize("NFC").replaceAll("\xa0", " ").replace(/\s+/g, " ").trim();
// f_tree.flat: dạng so khớp, bỏ vạch bảng
export const flat = (s: string): string => norm(s).replaceAll("‖", " ").replaceAll(" | ", " ").replace(/\s+/g, " ").trim();
export const fold = (s: string): string => norm(s).toLowerCase().replaceAll("đ", "d").normalize("NFD").replace(/\p{Mn}/gu, "");

const ASK = new RegExp(`${B0}(bao lâu|bao nhiêu|mấy|ai|khi nào|lúc nào|nào|gì|ở đâu|thế nào|ra sao|có phải|hay không|được không)${B1}|(?:không|chưa)\\s*$`, "iu");
// h_core.subquestions: tách câu hỏi nhiều vế, không dùng LLM
export function subquestions(q: string): string[] {
  const out: string[] = [];
  let ctx = "";
  for (let seg of q.split(/\?|;|,|\s+và\s+|:/)) {
    seg = seg.replace(/^[ .]+|[ .]+$/g, "");
    if (!seg) continue;
    if (ASK.test(seg)) {
      out.push(ctx && !out.length ? `${ctx} ${seg}`.trim() : seg);
      ctx = "";
    } else ctx = `${ctx} ${seg}`.trim();
  }
  return out;
}
