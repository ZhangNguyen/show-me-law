// Chạy POST /ask từ đầu đến cuối trên máy với D1/Vectorize giả và OpenRouter giả: lượt 1, cờ Jev, lượt 2, P2, trần chi phí.
//   node --experimental-sqlite --experimental-strip-types worker/test/ask.ts
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { root, read } from "./fake.ts";

const tmp = path.join(os.tmpdir(), `legalrag-ask-${process.pid}.sqlite`);
fs.copyFileSync(new URL("ingest/out/legalrag.sqlite", root), tmp);
process.env.FAKE_DB = tmp;
const { env } = await import("./fake.ts?rw");
const { default: worker } = await import("../src/index.ts");
const { answerStream } = await import("../src/llm.ts");
await env.DB.prepare("CREATE TABLE IF NOT EXISTS spend_daily(day TEXT PRIMARY KEY, usd REAL)").all();
await env.DB.prepare("CREATE TABLE IF NOT EXISTS ip_daily(day TEXT, ip TEXT, n INTEGER, PRIMARY KEY(day, ip))").all();

// answerStream: cắt JSON ở mọi vị trí vẫn ra đúng chữ
const sample = JSON.stringify({ answer: 'Dòng 1\n"trích" \\ é', claims: [] }).replace("é", "\\u00e9");
for (let n = 1; n < sample.length; n++) {
  const f = answerStream();
  let got = "";
  for (let i = 0; i < sample.length; i += n) got += f(sample.slice(i, i + n));
  assert.equal(got, 'Dòng 1\n"trích" \\ é', `cắt ${n}`);
}

const qvec: Record<string, number[]> = JSON.parse(read("experiments/M3/out/qvec.json"));
env.AI = { run: async (_m, i) => ({ data: i.text.map((t) => qvec[t]) }) };
env.OPENROUTER_API_KEY = "test"; env.OPENROUTER_URL = "http://fake"; env.DAILY_USD_CAP = "100"; env.DEBUG = "1"; env.DAILY_IP_LIMIT = "1000";

let script: { miss: number; gens: ((prompt: string) => object)[] };
let genCalls = 0;
globalThis.fetch = (async (url: any, init: any) => {
  const body = JSON.parse(init.body);
  if (String(url).endsWith("/alpha/decisions")) return Response.json({ answers: { miss_en: { type: "noul", noul: script.miss } }, usage: { cost: 0.001 } });
  const text = JSON.stringify(script.gens[genCalls++](body.messages[0].content));
  const sse = (o: object) => `data: ${JSON.stringify(o)}\n\n`;
  let s = ": OPENROUTER PROCESSING\n\n";
  for (let i = 0; i < text.length; i += 7) s += sse({ provider: "giả", choices: [{ delta: { content: text.slice(i, i + 7) } }] });
  s += sse({ choices: [{ delta: {}, finish_reason: "stop" }], usage: { cost: 0.01, prompt_tokens: 10, completion_tokens: 5 } }) + "data: [DONE]\n\n";
  return new Response(s);
}) as typeof fetch;

// trích đúng một đoạn của khối B0; bad = trích bịa
const good = (insufficient = false) => (p: string) => {
  const block = p.slice(p.indexOf("[B0] "));
  const quote = block.split("\n").slice(1).find((l) => l.length > 40)!.slice(0, 40);
  return { answer: "Trả lời.", claims: [{ block: "B0", quote }], insufficient };
};
const bad = (p: string) => ({ answer: "Bịa.", claims: [{ block: "B0", quote: "câu không hề có trong ngữ cảnh" }], insufficient: false });

const cases = JSON.parse(read("experiments/M3/out/vectors_100.json"));
const q = cases.find((c: any) => !c.gate && c.blocks2 && JSON.stringify(c.blocks) !== JSON.stringify(c.blocks2)).question;
const gated = cases.find((c: any) => c.gate)?.question;

async function ask(question: string, miss: number, gens: any[]) {
  script = { miss, gens }; genCalls = 0;
  const work: Promise<unknown>[] = [];
  const res = await worker.fetch(new Request("http://x/ask/ds", { method: "POST", body: JSON.stringify({ q: question }) }), env, { waitUntil: (p) => work.push(p) });
  if (res.status !== 200) return { status: res.status, events: [] as [string, any][] };
  const events = (await res.text()).trim().split("\n\n").map((e) => [/^event: (.*)$/m.exec(e)![1], JSON.parse(/^data: (.*)$/m.exec(e)![1])] as [string, any]);
  await Promise.all(work);
  const get = (n: string) => events.find((e) => e[0] === n)?.[1];
  assert.equal(get("error"), undefined, JSON.stringify(get("error")));
  return { status: 200, events, final: get("final"), cost: get("cost"), deltas: events.filter((e) => e[0] === "delta").map((e) => e[1].text).join("") };
}
const spent = async () => (await env.DB.prepare("SELECT sum(usd) AS s FROM spend_daily").all<{ s: number }>()).results[0].s ?? 0;

let r: any = await ask(q, 0.1, [good()]);
assert.equal(genCalls, 1); assert.equal(r.final.abstain, false); assert.equal(r.final.pass2, false); assert.equal(r.deltas, "Trả lời.");
assert.ok(r.final.cited_refs.length && r.final.quotes.length); assert.ok(Math.abs(r.cost.usd - 0.011) < 1e-9); assert.equal(r.cost.calls[0].provider, "giả");
console.log("ĐẠT lượt 1 đủ căn cứ: stream, không lượt 2");

r = await ask(q, 0.1, [bad, good()]);
assert.equal(genCalls, 2); assert.equal(r.final.pass2, true); assert.equal(r.final.abstain, false); assert.ok(r.events.some((e: any) => e[0] === "status" && e[1].clear));
console.log("ĐẠT trích sai -> lượt 2");

r = await ask(q, 0.9, [good(true), good()]);
assert.equal(genCalls, 2); assert.equal(r.deltas, ""); assert.equal(r.final.pass2, true); assert.equal(r.final.jev.flag, true);
console.log("ĐẠT Jev gắn cờ: không stream lượt 1, chạy lượt 2 sớm");

r = await ask(q, 0.9, [good(), good()]);
assert.equal(r.final.pass2, false); assert.ok(Math.abs(r.cost.usd - 0.021) < 1e-9); assert.ok(r.events.findIndex((e: any) => e[0] === "final") < r.events.findIndex((e: any) => e[0] === "cost"));
console.log("ĐẠT cờ nhầm: giữ lượt 1, vẫn tính tiền lượt 2");

r = await ask(q, 0.1, [bad, bad]);
assert.equal(r.final.abstain, true); assert.equal(r.final.answer, ""); assert.equal(r.final.cited_refs.length, 0); assert.ok(r.final.nearest.length);
console.log("ĐẠT P2: không có trích đúng -> từ chối, kèm văn bản gần nhất");

if (gated) {
  r = await ask(gated, 0.1, []);
  assert.equal(genCalls, 0); assert.equal(r.final.abstain, true);
  console.log("ĐẠT cổng từ chối: không gọi LLM");
}

env.DAILY_IP_LIMIT = "6"; // 5-6 lượt ở trên đã tính vào cùng một IP
await ask(q, 0.1, [good()]);
assert.equal((await ask(q, 0.1, [])).status, 429);
env.DAILY_IP_LIMIT = "1000";
console.log("ĐẠT giới hạn số câu mỗi IP mỗi ngày");

const total = await spent();
assert.ok(total > 0.05);
env.DAILY_USD_CAP = "0.01";
assert.equal((await ask(q, 0.1, [])).status, 429);
console.log(`ĐẠT trần chi phí: đã ghi ${total.toFixed(3)} USD (giả), vượt trần thì trả 429`);
fs.rmSync(tmp);
