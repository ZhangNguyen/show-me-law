// Prompt v2 sinh từ experiments/H/h_core.py (PROMPT_V2), chỉ đổi giới hạn 60 -> 500 từ (spec, người dùng chốt; CHƯA chấm điểm).
import type { Block } from "./types.ts";

export const PROMPT_V2 = "Bạn là trợ lý pháp lý. CHỈ dùng các khối ngữ cảnh dưới đây (mỗi khối có mã [B#] và nhãn văn bản).\nTrả về DUY NHẤT JSON: {\"answer\": \"...\", \"claims\": [{\"block\": \"B#\", \"quote\": \"...\"}], \"insufficient\": false}\n- answer: ngắn gọn, tối đa 500 từ, đi thẳng vào ý được hỏi.\n- claims: mỗi văn bản, mỗi Điều/Khoản mà answer dựa vào phải có ít nhất 1 claim riêng (kể cả Điều quy định hiệu lực/thời điểm áp dụng nếu answer nói về hiệu lực). quote = 5–25 từ chép NGUYÊN VĂN liên tục từ khối đó, không thêm \"...\".\n- Nếu ngữ cảnh không đủ (khác địa phương/đối tượng, không có số liệu) thì insufficient=true, claims=[].\n";

export function genPrompt(q: string, blocks: Block[]): string {
  const ctx = blocks.map(([r, t], i) => `[B${i}] ${r.doc_number} | ${r.article} ${r.path ? "› " + r.path : ""}\n${t}`).join("\n\n");
  return `${PROMPT_V2}Không dùng công cụ.\nCÂU HỎI: ${q}\n\n${ctx}`;
}
