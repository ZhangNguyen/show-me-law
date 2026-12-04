// So bản TypeScript với bản Python (experiments/M3/out/vectors_100.json), chạy local trên DB đã nạp.
//   node --experimental-sqlite --experimental-strip-types worker/test/local.ts [số câu]
import { createHash } from "node:crypto";
import type { Block } from "../src/types.ts";
import { retrieve } from "../src/pipeline.ts";
import { env, read, count } from "./fake.ts";

const qvec: Record<string, number[]> = JSON.parse(read("experiments/M3/out/qvec.json"));
const cases = JSON.parse(read("experiments/M3/out/vectors_100.json")).slice(0, Number(process.argv[2] ?? 1e9));
const embed = async (texts: string[]) => texts.map((t) => { if (!qvec[t]) throw new Error("thiếu vector: " + t); return qvec[t]; });

const canon = (r: any) => JSON.stringify(Object.keys(r).sort().map((k) => [k, r[k]]));
const pack = (blocks: Block[]) => blocks.map(([r, t]) => `${canon(r)} ${createHash("sha1").update(t, "utf8").digest("hex")} ${t.length}`);
const want = (b: any[]) => b.map(([r, h, n]) => `${canon(r)} ${h} ${n}`);
const diff = (a: string[], b: string[]) => {
  const i = a.findIndex((x, j) => x !== b[j]);
  const at = i < 0 ? a.length : i;
  return `khối ${at}/${a.length} vs ${b.length}\n     TS: ${a[at]}\n     Py: ${b[at]}`;
};

const bad: Record<string, string[]> = { sel: [], s1: [], gate: [], blocks: [], blocks2: [], error: [] };
const stats = { q1: [] as number[], t1: [] as number[], q2: [] as number[], t2: [] as number[] };
let n2 = 0;
for (const c of cases) {
  try {
    count.queries = count.trips = 0;
    const r = await retrieve(env, embed, c.question);
    stats.q1.push(count.queries); stats.t1.push(count.trips);
    if (JSON.stringify(r.sel) !== JSON.stringify(c.sel)) bad.sel.push(`${c.id}: TS ${r.sel} | Py ${c.sel}`);
    if (Math.abs(r.s1 - c.s1) > 1e-4) bad.s1.push(`${c.id}: ${r.s1} vs ${c.s1}`);
    if (r.gate.split(" ")[0] !== c.gate.split(" ")[0]) bad.gate.push(`${c.id}: TS '${r.gate}' | Py '${c.gate}'`);
    const a = pack(r.blocks), b = want(c.blocks);
    if (a.join() !== b.join()) bad.blocks.push(`${c.id}: ${diff(a, b)}`);
    if (c.blocks2) {
      n2++;
      count.queries = count.trips = 0;
      const a2 = pack(await r.pass2()), b2 = want(c.blocks2);
      stats.q2.push(count.queries); stats.t2.push(count.trips);
      if (a2.join() !== b2.join()) bad.blocks2.push(`${c.id}: ${diff(a2, b2)}`);
    }
  } catch (e) { bad.error.push(`${c.id}: ${(e as Error).stack?.split("\n").slice(0, 3).join(" ")}`); }
}
const max = (a: number[]) => Math.max(0, ...a);
console.log(`${cases.length} câu (lượt 2: ${n2})`);
for (const [k, v] of Object.entries(bad)) { console.log(`${v.length ? "LỆCH" : "KHỚP"} ${k}: ${v.length}`); for (const x of v.slice(0, 3)) console.log("   ", x); }
console.log(`D1 mỗi câu, tối đa: lượt 1 ${max(stats.q1)} câu SQL / ${max(stats.t1)} lượt gọi; lượt 2 thêm ${max(stats.q2)} câu SQL / ${max(stats.t2)} lượt gọi`);
process.exit(Object.values(bad).some((v) => v.length) ? 1 : 0);
