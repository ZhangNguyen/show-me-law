// Deploy và đo M3 bằng một lệnh. Chạy trong thư mục worker:  node deploy.mjs
// Dùng đăng nhập Wrangler sẵn có trên máy. Chạy lại được: bước nào xong rồi thì bỏ qua. Mọi thứ ghi vào deploy-log.txt.
import fs from "node:fs";
import { spawn, spawnSync } from "node:child_process";

const NAME = "legalrag", VECTORS = 2060, DOCS = 108;
process.chdir(new URL(".", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1"));
const LOG = "deploy-log.txt";
fs.writeFileSync(LOG, `bắt đầu ${new Date().toISOString()}\n`);
const log = (s) => { console.log(s); fs.appendFileSync(LOG, s + "\n"); };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function run(cmd, { quiet = false } = {}) {
  log(`\n> ${cmd}`);
  const r = spawnSync(cmd, { shell: true, encoding: "utf8", maxBuffer: 1 << 27, env: { ...process.env, CI: "true" } });
  const out = (r.stdout || "") + (r.stderr || "");
  fs.appendFileSync(LOG, out + `(mã thoát ${r.status})\n`);
  if (!quiet) console.log(out.split("\n").slice(-12).join("\n"));
  return { ok: r.status === 0, out, stdout: r.stdout || "" };
}
function stop(msg) { log(`\nDỪNG: ${msg}\nGửi cho Claude: chỉ cần nhắn "xong", log nằm ở worker/${LOG}.`); process.exit(1); }
const must = (cmd, opt) => { const r = run(cmd, opt); if (!r.ok) stop(`lệnh lỗi: ${cmd}`); return r; };

for (const f of ["../ingest/out/batch-0001.sql", "../ingest/out/batch-0001.vectors.ndjson", "../experiments/M3/out/vectors_100.json"])
  if (!fs.existsSync(f)) stop(`thiếu file ${f}`);

// 1. D1
const dbId = () => {
  const r = must("npx wrangler d1 list --json", { quiet: true });
  const list = JSON.parse(r.stdout.slice(r.stdout.indexOf("[")));
  return list.find((d) => d.name === NAME)?.uuid;
};
let id = dbId();
if (!id) { must(`npx wrangler d1 create ${NAME}`); id = dbId(); }
if (!id) stop("không lấy được database_id");
// ghi lại cả file để không có binding trùng nếu Wrangler tự thêm
fs.writeFileSync("wrangler.jsonc", `{
  "name": "${NAME}",
  "main": "src/index.ts",
  "compatibility_date": "2026-11-01",
  "ai": { "binding": "AI" },
  "d1_databases": [{ "binding": "DB", "database_name": "${NAME}", "database_id": "${id}" }],
  "vectorize": [{ "binding": "VEC", "index_name": "${NAME}" }],
  // DEBUG=1 mở đường /check để so với bản Python; tắt trước khi công bố demo
  // DAILY_USD_CAP: trần chi OpenRouter mỗi ngày (USD). Khóa API đặt bằng `wrangler secret put OPENROUTER_API_KEY`, KHÔNG ghi ở đây.
  "vars": { "DEBUG": "0", "GEN_MODEL": "openai/gpt-6-luna", "GEN_EFFORT": "low", "DAILY_USD_CAP": "0.5", "DAILY_IP_LIMIT": "30" },
  "assets": { "directory": "./public" },
  "observability": { "enabled": true }
}
`);

// 2. Vectorize (đã tồn tại thì lệnh báo lỗi, bỏ qua; kiểm lại bằng info)
run(`npx wrangler vectorize create ${NAME} --dimensions=1024 --metric=cosine`);
run(`npx wrangler vectorize create-metadata-index ${NAME} --property-name=doc --type=string`);
// Cloudflare tạo chỉ mục bất đồng bộ ("enqueued"): phải đợi nó hiện ra rồi mới chèn vector
const hasIndex = () => /(^|[│|\s])doc([│|\s]|$)/m.test(run(`npx wrangler vectorize list-metadata-index ${NAME}`, { quiet: true }).out);
let ready = false;
for (let i = 0; i < 30 && !(ready = hasIndex()); i++) { log("đợi metadata index 'doc'..."); await sleep(10000); }
if (!ready) stop("sau 5 phút vẫn chưa thấy metadata index 'doc'");

// 3. Nạp D1
const docs = () => {
  const r = run(`npx wrangler d1 execute ${NAME} --remote --yes --json --command "SELECT COUNT(*) AS n FROM documents"`, { quiet: true });
  const m = r.ok && r.stdout.match(/"n":\s*(\d+)/);
  return m ? Number(m[1]) : /no such table/i.test(r.out) ? 0 : stop("không đọc được D1");
};
const before = docs();
if (before === 0) must(`npx wrangler d1 execute ${NAME} --remote --yes --file=../ingest/out/batch-0001.sql`);
else log(`D1 đã có ${before} văn bản, không nạp lại`);
if (docs() !== DOCS) stop(`D1 không đủ ${DOCS} văn bản`);

// 4. Nạp Vectorize rồi đợi (Vectorize ghi bất đồng bộ)
const count = () => Number(run(`npx wrangler vectorize info ${NAME} --json`, { quiet: true }).out.match(/"vectorCount":\s*(\d+)/)?.[1] ?? 0);
if (count() < VECTORS) must(`npx wrangler vectorize insert ${NAME} --file=../ingest/out/batch-0001.vectors.ndjson`);
let n = 0;
for (let i = 0; i < 30 && (n = count()) < VECTORS; i++) { log(`đợi Vectorize: ${n}/${VECTORS}`); await sleep(10000); }
if ((n = count()) < VECTORS) stop(`Vectorize mới có ${n}/${VECTORS} (nếu 'info' không in được số, xem log)`);

// 5. Deploy
const dep = must("npx wrangler deploy");
const url = dep.out.match(/https:\/\/[^\s]+\.workers\.dev/)?.[0];
if (!url) stop("không thấy URL trong kết quả deploy");
log(`URL: ${url}`);
await sleep(15000);

// 6. Đo, trong lúc đó wrangler tail ghi CPU time
const tailFd = fs.openSync("tail.json", "w");
const tail = spawn(`npx wrangler tail ${NAME} --format json`, { shell: true, stdio: ["ignore", tailFd, "ignore"], detached: process.platform !== "win32" });
await sleep(10000);
const bench = run(`node test/remote.mjs ${url}`);
await sleep(10000);
if (process.platform === "win32") spawnSync(`taskkill /pid ${tail.pid} /T /F`, { shell: true });
else try { process.kill(-tail.pid); } catch {}
run("node ../spike/cpu_report.mjs tail.json");
if (!bench.ok) stop("đo lỗi");
log(`\nXONG. Nhắn "xong" cho Claude, kết quả nằm ở worker/${LOG}.`);
process.exit(0);
