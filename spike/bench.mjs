// Chay: node bench.mjs https://legalrag-spike.<ten>.workers.dev
import fs from "node:fs";
const base = process.argv[2]?.replace(/\/$/, "");
if (!base) { console.error("Thiếu URL của Worker"); process.exit(1); }
const qs = fs.readFileSync(new URL("../data/eval/legal_benchmark_v2.jsonl", import.meta.url), "utf8")
  .split("\n").filter((l) => l.trim()).slice(0, 50).map((l) => JSON.parse(l).question);
const pct = (a, p) => a.length ? [...a].sort((x, y) => x - y)[Math.min(a.length - 1, Math.floor(p * a.length))] : null;
const out = {};

const cosAll = [];
for (const from of [0, 7, 53]) {
  const r = await fetch(`${base}/s2?from=${from}`);
  const j = await r.json().catch(() => ({}));
  if (!j.cos) { console.log("S2 lỗi:", r.status, j.error || ""); break; }
  cosAll.push(...j.cos.map((x) => x.cos));
}
if (cosAll.length) console.log("S2 cosine Workers AI so với Ollama:", { n: cosAll.length, min: Math.min(...cosAll), p50: pct(cosAll, 0.5) });
out.s2 = cosAll;

for (const stage of ["embed", "search", "context", "full"]) {
  const rows = [];
  for (const q of qs) {
    const t0 = performance.now();
    const r = await fetch(`${base}/${stage}`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ q }) });
    const body = await r.text();
    let j = {}; try { j = JSON.parse(body); } catch { j = { error: body.slice(0, 120) }; }
    rows.push({ status: r.status, client_ms: Math.round(performance.now() - t0), ...j });
  }
  out[stage] = rows;
  const ok = rows.filter((x) => x.status === 200);
  const col = (k) => { const a = ok.map((x) => x[k]).filter((v) => v != null); return a.length ? `${pct(a, 0.5)}/${pct(a, 0.95)}` : "-"; };
  console.log(stage.padEnd(8), `ok ${ok.length}/${rows.length}`, "p50/p95 ms:", { client: col("client_ms"), total: col("total_ms"), embed: col("embed_ms"), search: col("search_ms"), context: col("context_ms") }, "ctx_chars", col("ctx_chars"));
  const bad = rows.find((x) => x.status !== 200);
  if (bad) console.log("   lỗi đầu tiên:", bad.status, bad.error);
}
fs.writeFileSync(new URL("./bench.json", import.meta.url), JSON.stringify(out));
