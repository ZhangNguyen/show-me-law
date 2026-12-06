// Chạy toàn bộ đường /ask trên máy (D1/Vectorize giả từ ingest/out), gọi OpenRouter thật cho embedding bge-m3 và câu trả lời.
// Không dính hạn CPU gói Free. Chạy từ thư mục gốc dự án, cần OPENROUTER_API_KEY trong môi trường:
//   node --experimental-sqlite --experimental-strip-types --no-warnings worker/test/bench.ts [file.jsonl] [số câu] [file kết quả]
// Mặc định: data/eval/legal_benchmark_25.jsonl. Kết quả: experiments/B25/out.jsonl (mỗi dòng một câu).
// Chi phí ước tính: khoảng 0,0015 USD mỗi câu (đo ngày 2026-12-04), embedding không đáng kể.
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { root, read } from "./fake.ts";

const key = process.env.OPENROUTER_API_KEY;
if (!key) { console.error("DỪNG: thiếu OPENROUTER_API_KEY trong môi trường."); process.exit(1); }
const input = process.argv[2] ?? "data/eval/legal_benchmark_25.jsonl";
const limit = Number(process.argv[3] ?? 1e9);
const outName = process.argv[4] ?? "experiments/B25/out.jsonl"; // đường dẫn tính từ gốc dự án

const tmp = path.join(os.tmpdir(), `legalrag-bench-${process.pid}.sqlite`);
fs.copyFileSync(new URL("ingest/out/legalrag.sqlite", root), tmp);
process.env.FAKE_DB = tmp;
const { env } = await import("./fake.ts?rw");
const { default: worker } = await import("../src/index.ts");
await env.DB.prepare("CREATE TABLE IF NOT EXISTS spend_daily(day TEXT PRIMARY KEY, usd REAL)").all();
await env.DB.prepare("CREATE TABLE IF NOT EXISTS ip_daily(day TEXT, ip TEXT, n INTEGER, PRIMARY KEY(day, ip))").all();

async function embed(texts: string[]): Promise<number[][]> {
  const r = await fetch("https://openrouter.ai/api/v1/embeddings", {
    method: "POST", headers: { Authorization: `Bearer ${key}`, "Content-Type": "application/json" },
    body: JSON.stringify({ model: "baai/bge-m3", input: texts }),
  });
  const j: any = await r.json().catch(() => ({}));
  if (!r.ok || !j.data) throw new Error(`embedding lỗi ${r.status}: ${JSON.stringify(j).slice(0, 300)}`);
  return j.data.sort((a: any, b: any) => a.index - b.index).map((d: any) => d.embedding);
}
env.AI = { run: async (_m: string, i: { text: string[] }) => ({ data: await embed(i.text) }) } as any;
Object.assign(env, { OPENROUTER_API_KEY: key, GEN_MODEL: "openai/gpt-6-luna", GEN_EFFORT: "low", DAILY_USD_CAP: "1", DAILY_IP_LIMIT: "1000", DEBUG: "1" });

// Kiểm vector OpenRouter có giống vector Workers AI đã dùng nạp kho không (cosine trên 5 câu đã có vector sẵn)
const qvec: Record<string, number[]> = JSON.parse(read("experiments/M3/out/qvec.json"));
const probe = Object.keys(qvec).slice(0, 5);
const got = await embed(probe);
const cos = (a: number[], b: number[]) => { let d = 0, x = 0, y = 0; for (let i = 0; i < a.length; i++) { d += a[i] * b[i]; x += a[i] ** 2; y += b[i] ** 2; } return d / Math.sqrt(x * y); };
const sims = probe.map((t, i) => cos(got[i], qvec[t]));
console.log("cosine vector OpenRouter vs Workers AI (5 câu):", sims.map((s) => s.toFixed(4)).join(" "));
if (Math.min(...sims) < 0.98) { console.error("DỪNG: vector khác nhau quá nhiều (<0.98), kết quả truy xuất sẽ không đại diện cho bản deploy."); process.exit(1); }

const items = fs.readFileSync(new URL(input, root), "utf8").trim().split("\n").map((l) => JSON.parse(l)).slice(0, limit);
const outFile = new URL(outName, root);
fs.mkdirSync(new URL(".", outFile), { recursive: true });
fs.writeFileSync(outFile, "");
let spent = 0;
for (const [n, it] of items.entries()) {
  const t0 = Date.now(), work: Promise<unknown>[] = [];
  const row: any = { id: it.id, question: it.question };
  try {
    const res = await worker.fetch(new Request("http://local/ask", { method: "POST", body: JSON.stringify({ q: it.question }) }), env, { waitUntil: (p) => work.push(p) });
    if (res.status !== 200) { row.error = `HTTP ${res.status} ${await res.text()}`; }
    else {
      const events = (await res.text()).trim().split("\n\n").map((e) => [/^event: (.*)$/m.exec(e)![1], JSON.parse(/^data: (.*)$/m.exec(e)![1])] as [string, any]);
      const get = (k: string) => events.find((e) => e[0] === k)?.[1];
      row.final = get("final"); row.cost = get("cost"); row.error = get("error")?.error;
      row.deltas = events.filter((e) => e[0] === "delta").map((e) => e[1].text).join("");
      spent += row.cost?.usd ?? 0;
    }
    await Promise.all(work);
  } catch (e) { row.error = String((e as Error)?.message ?? e); }
  row.ms = Date.now() - t0;
  fs.appendFileSync(outFile, JSON.stringify(row) + "\n");
  console.log(`${n + 1}/${items.length} ${it.id} ${row.error ? "LỖI " + row.error.slice(0, 80) : row.final?.abstain ? "từ chối" : "ok"} ${row.ms} ms`);
}
console.log(`xong. Chi phí LLM ước tính: ${spent.toFixed(4)} USD. Kết quả: ${outName}`);
