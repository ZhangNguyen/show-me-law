// Ghi ngữ cảnh lượt 1/2 của mọi câu trong bộ kiểm M3 ra experiments/M4/out/blocks.json (đầu vào cho experiments/M4/reference.py).
import fs from "node:fs";
import { retrieve } from "../src/pipeline.ts";
import { env, read, root } from "./fake.ts";

const qvec: Record<string, number[]> = JSON.parse(read("experiments/M3/out/qvec.json"));
const embed = async (texts: string[]) => texts.map((t) => qvec[t]);
const out = [];
for (const c of JSON.parse(read("experiments/M3/out/vectors_100.json"))) {
  const r = await retrieve(env, embed, c.question);
  out.push({ key: `${c.set}/${c.id}`, q: c.question, sel: r.sel, blocks: r.blocks, blocks2: c.blocks2 ? await r.pass2() : null });
}
fs.writeFileSync(new URL("experiments/M4/out/blocks.json", root), JSON.stringify(out));
console.log("đã ghi", out.length, "câu");
