// Giao diện ở M6.
//   POST /ask       {q}                 trả lời có trích dẫn, dạng SSE (status, delta, final, cost | error)
//   POST /retrieve  {q}                 lượt 1 (đường đo CPU)
//   POST /retrieve2 {q}                 lượt 1 + lượt 2 (đường đo CPU)
//   POST /check     {q, vectors, pass2} chỉ khi DEBUG=1: dùng vector của bộ kiểm, trả sha1 từng khối
import type { Env, Block } from "./types.ts";
import { meter } from "./meter.ts";
import { answer } from "./answer.ts";
import { overBudget } from "./budget.ts";
import { retrieve, type Embed } from "./pipeline.ts";

const MODEL = "@cf/baai/bge-m3";
const DEFAULT_GEN = "openai/gpt-6-luna";
const COMPARE = new Set([DEFAULT_GEN, "deepseek/deepseek-v4-flash-0731"]); // chỉ DEBUG mới được chọn model, trong danh sách này

const embedWith = (env: Env): Embed => async (texts) => (await env.AI.run(MODEL, { text: texts })).data;

async function ask(req: Request, env: Env, ctx?: { waitUntil(p: Promise<unknown>): void }): Promise<Response> {
  const body = (await req.json().catch(() => ({}))) as { q?: string; model?: string };
  const q = String(body.q ?? "").trim().slice(0, 1000);
  if (!q) return Response.json({ error: "thiếu q" }, { status: 400 });
  if (!env.OPENROUTER_API_KEY) return Response.json({ error: "chưa đặt OPENROUTER_API_KEY" }, { status: 503 });
  if (await overBudget(env)) return Response.json({ error: "đã chạm trần chi tiêu hôm nay" }, { status: 429 });
  const model = env.DEBUG === "1" && body.model && COMPARE.has(body.model) ? body.model : (env.GEN_MODEL ?? DEFAULT_GEN);

  const { readable, writable } = new TransformStream<Uint8Array, Uint8Array>();
  const writer = writable.getWriter(), enc = new TextEncoder();
  const send = (event: string, data: unknown) => { writer.write(enc.encode(`event: ${event}\ndata: ${JSON.stringify(data)}\n\n`)).catch(() => {}); };
  const work = answer(env, embedWith(env), model, q, send)
    .catch((e) => { console.error(e); send("error", { error: String((e as Error)?.message ?? e) }); })
    .finally(() => writer.close().catch(() => {}));
  ctx?.waitUntil(work);
  return new Response(readable, { headers: { "content-type": "text/event-stream; charset=utf-8", "cache-control": "no-store" } });
}

async function sha1(s: string): Promise<string> {
  const h = await crypto.subtle.digest("SHA-1", new TextEncoder().encode(s));
  return [...new Uint8Array(h)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

export default {
  async fetch(req: Request, env: Env, ctx?: { waitUntil(p: Promise<unknown>): void }): Promise<Response> {
    const url = new URL(req.url);
    // /ask/<nhãn> giống /ask, để wrangler tail tách CPU theo từng model khi đo
    if (req.method === "POST" && /^\/ask(\/[a-z0-9]+)?$/.test(url.pathname)) return ask(req, env, ctx);
    const check = url.pathname === "/check" && env.DEBUG === "1";
    if (req.method !== "POST" || !(check || url.pathname === "/retrieve" || url.pathname === "/retrieve2"))
      return new Response("POST /retrieve {q}", { status: 404 });
    try {
      const body = (await req.json()) as { q?: string; pass2?: boolean; vectors?: Record<string, number[]> };
      const q = String(body.q ?? "").trim().slice(0, 1000);
      if (!q) return Response.json({ error: "thiếu q" }, { status: 400 });
      const start = Date.now();
      let embed_ms = 0;
      const embed: Embed = async (texts) => {
        if (check && body.vectors && texts.every((t) => body.vectors![t])) return texts.map((t) => body.vectors![t]);
        const t0 = Date.now();
        const out = (await env.AI.run(MODEL, { text: texts })).data;
        embed_ms += Date.now() - t0;
        return out;
      };
      const m = meter(env);
      const r = await retrieve(m.env, embed, q);
      const pass2 = url.pathname === "/retrieve2" || (check && body.pass2) ? await r.pass2() : null;
      const total_ms = Date.now() - start;
      const show = async (blocks: Block[]) =>
        check ? Promise.all(blocks.map(async ([ref, t]) => [ref, await sha1(t), t.length])) : blocks.map(([ref, t]) => [ref, null, t.length]);
      return Response.json({ s1: r.s1, sel: r.sel, gate: r.gate, blocks: await show(r.blocks), blocks2: pass2 && (await show(pass2)), embed_ms, total_ms, d1: m.stats });
    } catch (e) {
      console.error(e);
      return Response.json({ error: String((e as Error)?.message ?? e) }, { status: 500 });
    }
  },
};
