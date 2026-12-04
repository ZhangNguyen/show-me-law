// So code M4 (TypeScript) với kết quả chuẩn của Python (experiments/M4/out/expected.json).
//   node --experimental-sqlite --experimental-strip-types worker/test/m4.ts
import { genPrompt } from "../src/prompt.ts";
import { jevState } from "../src/llm.ts";
import { verify, parseJson, supportRefs } from "../src/verify.ts";
import { loadDocs } from "../src/context.ts";
import { keep } from "../src/answer.ts";
import { env, read, count } from "./fake.ts";

const blocks = new Map<string, any>(JSON.parse(read("experiments/M4/out/blocks.json")).map((c: any) => [c.key, c]));
const exp = JSON.parse(read("experiments/M4/out/expected.json"));
const canon = (list: any[]) => list.map((r) => JSON.stringify(Object.keys(r).sort().map((k) => [k, r[k]]))).join("\n");
const bad: Record<string, string[]> = { prompt: [], jev_state: [], cites: [], bad_count: [], keep: [], support: [], parse_json: [], error: [] };
let passes = 0, trips = 0;
for (const e of exp.cases) {
  const c = blocks.get(e.key);
  try {
    const sup = await supportRefs(env, c.sel, await loadDocs(env, c.sel));
    if (canon(sup) !== canon(e.support)) bad.support.push(`${e.key}: TS ${canon(sup)} | Py ${canon(e.support)}`);
    for (const [i, p] of e.passes.entries()) {
      const b = i ? c.blocks2 : c.blocks, id = `${e.key} lượt ${i + 1}`;
      passes++;
      if (genPrompt(c.q, b) !== p.prompt) bad.prompt.push(id);
      if (jevState(c.q, b) !== p.state) bad.jev_state.push(id);
      count.trips = 0;
      const v = await verify(env, p.js, b);
      trips = Math.max(trips, count.trips);
      if (canon(v.cites) !== canon(p.cites)) bad.cites.push(`${id}\n     TS: ${canon(v.cites)}\n     Py: ${canon(p.cites)}`);
      if (v.bad !== p.bad) bad.bad_count.push(`${id}: ${v.bad} vs ${p.bad}`);
      if (keep({ js: p.js, cites: v.cites }) !== p.keep) bad.keep.push(id);
    }
  } catch (err) { bad.error.push(`${e.key}: ${(err as Error).stack?.split("\n").slice(0, 3).join(" ")}`); }
}
for (const [raw, want] of exp.parse) if (JSON.stringify(parseJson(raw)) !== JSON.stringify(want)) bad.parse_json.push(`${JSON.stringify(raw)}: ${JSON.stringify(parseJson(raw))} vs ${JSON.stringify(want)}`);
console.log(`${exp.cases.length} câu, ${passes} lượt; verify tối đa ${trips} lượt gọi D1`);
for (const [k, v] of Object.entries(bad)) { console.log(`${v.length ? "LỆCH" : "KHỚP"} ${k}: ${v.length}`); for (const x of v.slice(0, 3)) console.log("   ", x); }
process.exit(Object.values(bad).some((v) => v.length) ? 1 : 0);
