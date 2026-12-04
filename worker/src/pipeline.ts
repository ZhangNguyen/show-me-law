// Đường truy xuất đầy đủ cho một câu hỏi. Gọi AI embed được truyền vào để test local thay được.
import type { Env, Block } from "./types.ts";
import { docNumbers, subquestions } from "./text.ts";
import { rank, foundDocs, selectDocs } from "./retrieve.ts";
import { assemble, expand, loadDocs, PASS1, PASS2 } from "./context.ts";
import { gate } from "./gate.ts";

export type Embed = (texts: string[]) => Promise<number[][]>;

export async function retrieve(env: Env, embed: Embed, q: string) {
  const found = await foundDocs(env, docNumbers(q));
  const [qv] = await embed([q]);
  const ranked = await rank(env, q, qv, found);
  const sel = await selectDocs(env, ranked);
  const docs = await loadDocs(env, sel);
  const [blocks, reason] = await Promise.all([assemble(env, q, ranked, sel, docs, PASS1), gate(env, q, sel, docs, ranked.s1)]);
  // lượt 2 (chỉ chạy khi LLM báo thiếu hoặc cổng Jev báo sớm, nối ở M4)
  const pass2 = async (): Promise<Block[]> => {
    const parts = subquestions(q);
    const queries = parts.length ? parts : [q];
    const vectors = await embed(queries);
    const [more, ranks] = await Promise.all([
      assemble(env, q, ranked, sel, docs, PASS2),
      Promise.all(queries.map((s, i) => rank(env, s, vectors[i], found))),
    ]);
    await expand(env, sel, docs, more, ranks);
    return more;
  };
  return { s1: ranked.s1, sel, gate: reason, blocks, pass2 };
}
