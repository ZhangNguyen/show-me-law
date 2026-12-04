// Gọi OpenRouter: sinh câu trả lời (stream) và Jev (Decisions API). Chi phí lấy từ usage.cost do OpenRouter trả về.
import type { Env, Block } from "./types.ts";

const BASE = "https://openrouter.ai/api";
const GEN_TIMEOUT = 60_000;

export interface Gen { text: string; cost: number; in_tok: number; out_tok: number; ms: number; ttft_ms: number | null; finish: string; provider: string }

const headers = (env: Env) => ({ Authorization: `Bearer ${env.OPENROUTER_API_KEY}`, "Content-Type": "application/json", "X-Title": "LegalRAG" });

export async function generate(env: Env, model: string, prompt: string, onDelta?: (t: string) => void): Promise<Gen> {
  const t0 = Date.now();
  const res = await fetch(`${env.OPENROUTER_URL ?? BASE}/v1/chat/completions`, {
    method: "POST",
    headers: headers(env),
    signal: AbortSignal.timeout(GEN_TIMEOUT),
    body: JSON.stringify({ model, messages: [{ role: "user", content: prompt }], stream: true, reasoning: { effort: env.GEN_EFFORT ?? "low" }, max_tokens: 8000 }),
  });
  if (!res.ok || !res.body) throw new Error(`OpenRouter ${res.status}: ${(await res.text()).slice(0, 300)}`);
  const out: Gen = { text: "", cost: 0, in_tok: 0, out_tok: 0, ms: 0, ttft_ms: null, finish: "", provider: "" };
  const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
  let buf = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += value;
    let nl: number;
    while ((nl = buf.indexOf("\n")) >= 0) {
      const line = buf.slice(0, nl).trim();
      buf = buf.slice(nl + 1);
      if (!line.startsWith("data:") || line.endsWith("[DONE]")) continue;
      const j = JSON.parse(line.slice(5));
      if (j.error) throw new Error(`OpenRouter: ${j.error.message ?? JSON.stringify(j.error)}`);
      out.provider = j.provider ?? out.provider;
      out.finish = j.choices?.[0]?.finish_reason ?? out.finish;
      const d: string | undefined = j.choices?.[0]?.delta?.content;
      if (d) {
        out.ttft_ms ??= Date.now() - t0;
        out.text += d;
        onDelta?.(d);
      }
      if (j.usage) { out.cost = j.usage.cost ?? 0; out.in_tok = j.usage.prompt_tokens ?? 0; out.out_tok = j.usage.completion_tokens ?? 0; }
    }
  }
  out.ms = Date.now() - t0;
  return out;
}

// LLM trả JSON; khi stream chỉ đưa cho người dùng phần chữ trong trường "answer". Gọi với từng mẩu, nhận phần chữ mới.
export function answerStream(): (delta: string) => string {
  let buf = "", at = -1, done = false;
  return (delta) => {
    if (done) return "";
    buf += delta;
    if (at < 0) {
      const m = /"answer"\s*:\s*"/.exec(buf);
      if (!m) return "";
      at = m.index + m[0].length;
    }
    let out = "";
    while (at < buf.length) {
      const c = buf[at];
      if (c === '"') { done = true; break; }
      if (c !== "\\") { out += c; at++; continue; }
      const n = buf[at + 1] === "u" ? 6 : 2;
      if (at + n > buf.length) break; // đợi đủ chuỗi thoát
      try { out += JSON.parse(`"${buf.slice(at, at + n)}"`); } catch { out += buf.slice(at + 1, at + n); }
      at += n;
    }
    return out;
  };
}

// ---- Jev (debate 6, A): state và câu hỏi chép nguyên từ experiments/D6/final/final_core.py ----
const NGAY = /ngày\s+\d+\s+tháng\s+\d+\s+năm\s+\d{4}/;
const HEAD = 160, MAXB = 12, TAU = 0.6, TIMEOUT = 3000;

export function jevState(q: string, blocks: Block[]): string {
  const lines = [`CÂU HỎI: ${q}`, "", "NGỮ CẢNH LƯỢT 1 (chỉ phần đầu mỗi khối):"];
  blocks.slice(0, MAXB).forEach(([r, t], i) => {
    if (r.path === "toàn văn" || r.path === "phần đầu") {
      const m = NGAY.exec(t.slice(0, 600));
      if (m) t = t.slice(m.index + m[0].length);
      if (t.slice(0, 400).includes("Căn cứ")) t = t.split("Căn cứ")[0];
    }
    const lab = [r.doc_number, r.article, r.path && r.path !== r.article ? r.path : ""].filter(Boolean).join(" ");
    lines.push(`[B${i}] ${lab}: ` + t.slice(0, HEAD).split(/\s+/).filter(Boolean).join(" "));
  });
  return lines.join("\n");
}

const QUESTIONS = {
  miss_en: { type: "noul", instructions: "Does answering the question require a legal document or topic that is NOT among the retrieved context blocks (e.g. the question asks about a second law, a different subject, or something the listed documents do not regulate)?" },
  suff_en: { type: "noul", instructions: "A legal QA system retrieved the context blocks listed in the state (only the first characters of each block are shown). Do these blocks come from the right legal documents and articles to fully answer every part of the question?" },
  cov_en: { type: "score", instructions: "How well do the retrieved context blocks cover what the question asks?", criteria: ["unrelated: the blocks are about a different subject", "partial: some parts of the question are covered, others are not", "full: the blocks address every part of the question"] },
};

export interface Jev { flag: boolean; miss: number | null; cost: number; ms: number; error?: string }

// mọi lỗi hoặc quá 3 s = không gắn cờ
export async function jev(env: Env, q: string, blocks: Block[]): Promise<Jev> {
  const t0 = Date.now();
  try {
    const res = await fetch(`${env.OPENROUTER_URL ?? BASE}/alpha/decisions`, {
      method: "POST",
      headers: headers(env),
      signal: AbortSignal.timeout(TIMEOUT),
      body: JSON.stringify({ model: env.JEV_MODEL ?? "typesafe/jev-1.14", state: jevState(q, blocks), questions: QUESTIONS }),
    });
    if (!res.ok) return { flag: false, miss: null, cost: 0, ms: Date.now() - t0, error: `HTTP ${res.status}` };
    const j: any = await res.json();
    const a = j.answers?.miss_en;
    const miss = a?.type === "noul" ? (a.noul as number) : null;
    return { flag: miss !== null && miss >= TAU, miss, cost: j.usage?.cost ?? 0, ms: Date.now() - t0, ...(miss === null ? { error: "refusal/missing" } : {}) };
  } catch (e) {
    return { flag: false, miss: null, cost: 0, ms: Date.now() - t0, error: String((e as Error).message ?? e) };
  }
}
