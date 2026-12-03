// Đọc log của `wrangler tail --format json` và in CPU time theo từng tầng. Chạy: node cpu_report.mjs tail.json
import fs from "node:fs";
const buf = fs.readFileSync(process.argv[2] || "tail.json");
const text = buf[0] === 0xff && buf[1] === 0xfe ? buf.toString("utf16le").slice(1) : buf.toString("utf8"); // PowerShell 5 ghi UTF-16
const events = [];
let depth = 0, start = -1, str = false, esc = false;
for (let i = 0; i < text.length; i++) {
  const c = text[i];
  if (str) { if (esc) esc = false; else if (c === "\\") esc = true; else if (c === '"') str = false; continue; }
  if (c === '"' && depth) str = true;
  else if (c === "{") { if (!depth++) start = i; }
  else if (c === "}" && depth && !--depth) { try { events.push(JSON.parse(text.slice(start, i + 1))); } catch {} }
}
const by = {};
for (const e of events) {
  if (!e.event?.request) continue;
  const k = new URL(e.event.request.url).pathname;
  (by[k] ||= { cpu: [], outcome: {} });
  if (typeof e.cpuTime === "number") by[k].cpu.push(e.cpuTime);
  by[k].outcome[e.outcome] = (by[k].outcome[e.outcome] || 0) + 1;
}
const pct = (a, p) => a.length ? a.sort((x, y) => x - y)[Math.min(a.length - 1, Math.floor(p * a.length))] : "không có cpuTime";
console.log("số sự kiện:", events.length);
for (const [k, v] of Object.entries(by)) console.log(k.padEnd(9), "n", v.cpu.length, "CPU ms p50", pct(v.cpu, 0.5), "p95", pct(v.cpu, 0.95), "max", pct(v.cpu, 1), JSON.stringify(v.outcome));
