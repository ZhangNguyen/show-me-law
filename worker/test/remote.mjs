// Đo bản đã deploy. Chạy trong thư mục worker:  node test/remote.mjs https://legalrag.<ten>.workers.dev
//   check : 60 câu, dùng vector của bộ kiểm -> so sel/s1/gate/khối với bản Python (D1 và Vectorize thật)
//   đo    : 50 câu lượt 1 và 50 câu lượt 1+2, embed bằng Workers AI -> độ trễ, số dòng D1 đọc
import fs from "node:fs";

const base = process.argv[2]?.replace(/\/$/, "");
if (!base) { console.error("Thiếu URL của Worker"); process.exit(1); }
const root = new URL("../../", import.meta.url);
const load = (p) => JSON.parse(fs.readFileSync(new URL(p, root), "utf8"));
const cases = load("experiments/M3/out/vectors_100.json").filter((c) => c.blocks2);
const qvec = load("experiments/M3/out/qvec.json");
const pick = (n) => cases.filter((_, i) => i % Math.floor(cases.length / n) === 0).slice(0, n);
const pct = (a, p) => a.length ? [...a].sort((x, y) => x - y)[Math.min(a.length - 1, Math.floor(p * a.length))] : "-";

async function post(path, body) {
  const t0 = performance.now();
  const r = await fetch(base + path, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
  const text = await r.text();
  let j;
  try { j = JSON.parse(text); } catch { j = { error: text.slice(0, 150) }; }
  return { status: r.status, ms: Math.round(performance.now() - t0), ...j };
}

const canon = (b) => (b || []).map(([r, h, n]) => JSON.stringify([Object.keys(r).sort().map((k) => [k, r[k]]), h, n])).join("\n");

const out = { check: [] };
const bad = { error: 0, sel: 0, gate: 0, blocks: 0, blocks2: 0 };
let maxS1 = 0;
for (const c of pick(60)) {
  const texts = [c.question, ...c.queries]; // các vế câu hỏi cho lượt 2, kèm vector
  const r = await post("/check", { q: c.question, pass2: true, vectors: Object.fromEntries(texts.map((t) => [t, qvec[t]])) });
  out.check.push({ id: c.id, ...r });
  if (r.status !== 200) { bad.error++; if (bad.error === 1) console.log("lỗi đầu tiên:", r.status, r.error); continue; }
  maxS1 = Math.max(maxS1, Math.abs(r.s1 - c.s1));
  bad.sel += JSON.stringify(r.sel) !== JSON.stringify(c.sel);
  bad.gate += r.gate.split(" ")[0] !== c.gate.split(" ")[0];
  bad.blocks += canon(r.blocks) !== canon(c.blocks);
  bad.blocks2 += canon(r.blocks2) !== canon(c.blocks2);
}
console.log("check 60 câu, số câu lệch so với Python:", bad, "| lệch s1 lớn nhất:", maxS1.toFixed(5));

for (const path of ["/retrieve", "/retrieve2"]) {
  const rows = [];
  for (const c of pick(50)) rows.push(await post(path, { q: c.question }));
  out[path] = rows;
  const ok = rows.filter((x) => x.status === 200);
  const col = (f) => { const a = ok.map(f); return `${pct(a, 0.5)}/${pct(a, 0.95)}`; };
  console.log(path.padEnd(10), `ok ${ok.length}/${rows.length}`, "p50/p95:", { client_ms: col((x) => x.ms), worker_ms: col((x) => x.total_ms), embed_ms: col((x) => x.embed_ms), d1_trips: col((x) => x.d1.trips), d1_rows_read: col((x) => x.d1.rows_read) });
  const err = rows.find((x) => x.status !== 200);
  if (err) console.log("   lỗi đầu tiên:", err.status, err.error);
}
fs.writeFileSync(new URL("./remote.json", import.meta.url), JSON.stringify(out));
