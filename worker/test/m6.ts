// M6: (1) đoạn trích đã kiểm có tô được trong nguyên văn không; (2) API đọc văn bản; (3) Turnstile.
//   node --experimental-sqlite --experimental-strip-types worker/test/m6.ts
// Dùng trích dẫn thật của Luna (test/m4.json, nếu có) và trích dẫn sinh giả của experiments/M4.
import assert from "node:assert/strict";
import fs from "node:fs";
import worker from "../src/index.ts";
import { verify } from "../src/verify.ts";
// @ts-ignore: file JavaScript của giao diện
import { fold, findQuote } from "../public/highlight.js";
import { env, read, root } from "./fake.ts";

const get = async (path: string) => {
  const r = await worker.fetch(new Request("http://x" + path), env);
  return { status: r.status, body: (await r.json()) as any };
};
// chữ của bản dựng giống Word (public/vanban), tách thẻ như domText ở trình duyệt
const ENTITY: Record<string, string> = { nbsp: "\u00a0", lt: "<", gt: ">", amp: "&", quot: '"' };
const docs = new Map<string, ReturnType<typeof fold>>();
async function folded(so: string) {
  if (!docs.has(so)) {
    const r = await get(`/api/doc?${new URLSearchParams({ so_hieu: so })}`);
    assert.equal(r.status, 200, so);
    const html = read(`worker/public/vanban/${r.body.file.replace(/\.docx$/i, "")}.htm`);
    const text = html.replace(/<\/?(p|div|td|th|tr|li|table|h[1-6]|br)\b[^>]*>/gi, "\n").replace(/<[^>]*>/g, "")
      .replace(/&(#x?[0-9a-f]+|\w+);/gi, (m, e) => e[0] === "#" ? String.fromCodePoint(parseInt(e[1] === "x" ? e.slice(2) : e.slice(1), e[1] === "x" ? 16 : 10)) : ENTITY[e] ?? m);
    docs.set(so, fold(text.normalize("NFC")));
  }
  return docs.get(so)!;
}
async function check(name: string, list: { so: string; quote: string }[]) {
  let ok = 0;
  const miss: string[] = [];
  for (const x of list) (findQuote(await folded(x.so), x.quote) ? ok++ : miss.push(`${x.so}: ${x.quote.slice(0, 90).replace(/\n/g, "⏎")}`));
  console.log(`${name}: tô được ${ok}/${list.length}`);
  for (const m of miss.slice(0, 4)) console.log("    không tô:", m);
}

const m4 = new URL("worker/test/m4.json", root);
if (fs.existsSync(m4)) {
  const rows = JSON.parse(fs.readFileSync(m4, "utf8")).rows.filter((r: any) => r.final);
  await check("trích dẫn thật", rows.flatMap((r: any) => r.final.quotes.map((q: any) => ({ so: q.doc_number, quote: q.quote }))));
}
const blocks = new Map<string, any>(JSON.parse(read("experiments/M4/out/blocks.json")).map((c: any) => [c.key, c]));
const synth: { so: string; quote: string }[] = [];
for (const e of JSON.parse(read("experiments/M4/out/expected.json")).cases)
  for (const [i, p] of e.passes.entries()) {
    const v = await verify(env, p.js, i ? blocks.get(e.key).blocks2 : blocks.get(e.key).blocks);
    for (const q of v.quotes) synth.push({ so: q.ref.doc_number!, quote: q.quote });
  }
await check("trích dẫn sinh giả", synth);

assert.equal((await get("/api/docs")).body.length, 108);
assert.equal((await get("/api/doc?so_hieu=khong-co")).status, 404);
assert.equal((await get("/api/config")).body.turnstile_sitekey, "");
env.DEBUG = "0";
for (const p of ["/retrieve", "/retrieve2", "/check"]) assert.equal((await worker.fetch(new Request("http://x" + p, { method: "POST", body: "{}" }), env)).status, 404);
console.log("ĐẠT API văn bản; đường debug đóng khi DEBUG=0");

env.TURNSTILE_SECRET = "s"; env.TURNSTILE_SITEKEY = "k"; env.OPENROUTER_API_KEY = "x";
globalThis.fetch = (async (_u: any, init: any) => Response.json({ success: JSON.parse(init.body).response === "đúng" })) as typeof fetch;
const post = (body: object) => worker.fetch(new Request("http://x/ask", { method: "POST", body: JSON.stringify(body) }), env);
assert.equal((await post({ q: "a" })).status, 403);
assert.equal((await post({ q: "a", token: "sai" })).status, 403);
assert.equal((await get("/api/config")).body.turnstile_sitekey, "k");
console.log("ĐẠT Turnstile: thiếu hoặc sai mã thì 403");
