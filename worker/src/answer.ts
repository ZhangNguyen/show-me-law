// Luồng trả lời S-J60 (spec §5, bước 6-10): cổng từ chối -> lượt 1 + Jev song song -> verify -> lượt 2 (R) -> P2.
import type { Env, Block, Doc, Ref } from "./types.ts";
import { retrieve, type Embed } from "./pipeline.ts";
import { loadDocs } from "./context.ts";
import { genPrompt } from "./prompt.ts";
import { generate, jev, answerStream, type Gen, type Jev } from "./llm.ts";
import { verify, parseJson, supportRefs, type Cite, type LlmJson, type Quote } from "./verify.ts";
import { addSpend } from "./budget.ts";
import { notices } from "./validity.ts";

const JEV_START_MS = 200;
export type Send = (event: string, data: unknown) => void;

interface Pass { blocks: Block[]; gen: Gen; js: LlmJson; parsed: boolean; cites: Cite[]; bad: number; quotes: Quote[] }

// P2: câu trả lời bị gắn insufficient chỉ giữ khi có >= 2 trích dẫn đã kiểm
export const keep = (p: { js: LlmJson; cites: Cite[] }) => p.cites.length > 0 && (!p.js.insufficient || p.cites.length >= 2);

function refsOf(blocks: Block[]): Ref[] {
  return [...new Map(blocks.map(([r]) => [JSON.stringify([r.doc_number, r.article, r.path]), r])).values()];
}

// Gửi các sự kiện status, delta, final; sau final còn một sự kiện cost (tính cả lượt 2 chạy thừa).
export async function answer(env: Env, embed: Embed, model: string, q: string, send: Send): Promise<void> {
  const t0 = Date.now();
  const r = await retrieve(env, embed, q);
  const retrieveMs = Date.now() - t0;
  let docs: Map<string, Doc> | undefined;
  const nearest = async () => { docs ??= await loadDocs(env, r.sel); return r.sel.map((k) => docs!.get(k)!.so_hieu); };
  if (r.gate) {
    send("final", { model, abstain: true, reason: r.gate, answer: "", cited_refs: [], quotes: [], support_refs: [], nearest: await nearest(), notices: await notices(env, q, []), retrieved_refs: refsOf(r.blocks), pass2: false, jev: null, timing: { retrieve_ms: retrieveMs, total_ms: Date.now() - t0 } });
    send("cost", { usd: 0, calls: [] });
    return;
  }

  const calls: (Omit<Gen, "text"> & { kind: string; parsed: boolean })[] = [];
  let spent = 0;
  const run = async (kind: string, blocks: Block[], prompt: string, onDelta?: (t: string) => void): Promise<Pass> => {
    const gen = await generate(env, model, prompt, onDelta);
    spent += gen.cost;
    const got = parseJson(gen.text);
    const { text, ...meta } = gen;
    calls.push({ ...meta, kind, parsed: got !== null });
    const js = got ?? { answer: text, claims: [], insufficient: false };
    return { blocks, gen, js, parsed: got !== null, ...(await verify(env, js, blocks)) };
  };

  const prompt1 = genPrompt(q, r.blocks);
  let held: string[] | null = []; // giữ chữ của lượt 1 đến khi Jev trả lời: câu bị gắn cờ thì không stream
  let flagged = false;
  let early: Promise<Pass | null> | null = null;
  let verdict: Jev | null = null;
  let second: Promise<[Block[], string] | null> | null = null;
  const prepare2 = () => (second ??= r.pass2().then((b) => { const p = genPrompt(q, b); return p === prompt1 ? null : ([b, p] as [Block[], string]); }));

  try {
    const visible = answerStream();
    const g1 = run("gen1", r.blocks, prompt1, (d) => {
      const t = visible(d);
      if (!t) return;
      if (held) held.push(t); else if (!flagged) send("delta", { text: t });
    });
    g1.catch(() => {});
    await new Promise((ok) => setTimeout(ok, JEV_START_MS));
    verdict = await jev(env, q, r.blocks);
    spent += verdict.cost;
    if (verdict.flag) {
      flagged = true;
      send("status", { message: "đang tìm thêm căn cứ…" });
      early = prepare2().then((x) => (x ? run("gen2", x[0], x[1]) : null));
      early.catch(() => {});
    } else if (held.length) send("delta", { text: held.join("") });
    held = null;

    const p1 = await g1;
    let best = p1, usedPass2 = false;
    const need2 = Boolean(p1.js.insufficient) || !p1.cites.length;
    if (need2) {
      if (!early) {
        send("status", { message: "đang tìm thêm căn cứ…", clear: true });
        early = prepare2().then((x) => (x ? run("gen2", x[0], x[1]) : null));
      }
      const p2 = await early;
      if (p2) { usedPass2 = true; if (keep(p2) || !keep(p1)) best = p2; }
    }

    const ok = keep(best);
    docs = await loadDocs(env, r.sel);
    send("final", {
      model,
      abstain: !ok,
      reason: ok ? "" : "llm insufficient / no verified quote (P2)",
      answer: ok ? String(best.js.answer ?? "") : "",
      partial: ok && Boolean(best.js.insufficient),
      cited_refs: ok ? best.cites : [],
      quotes: ok ? best.quotes : [],
      support_refs: ok ? await supportRefs(env, r.sel, docs) : [],
      nearest: ok ? [] : await nearest(),
      notices: await notices(env, q, ok ? best.cites : []),
      retrieved_refs: refsOf(best.blocks),
      bad_claims: best.bad,
      pass2: usedPass2,
      jev: verdict && { flag: verdict.flag, miss: verdict.miss, ms: verdict.ms, error: verdict.error },
      timing: { retrieve_ms: retrieveMs, total_ms: Date.now() - t0 },
    });
    if (early && !need2) await early.catch(() => null); // gắn cờ nhầm: người dùng đã có câu trả lời, đợi để ghi đủ chi phí
    send("cost", { usd: spent, calls });
  } finally {
    await addSpend(env, spent);
  }
}
