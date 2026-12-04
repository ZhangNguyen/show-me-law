// Đo M4 bằng một lệnh. Chạy trong thư mục worker:  node measure.mjs
// Cần trước: đã nạp tiền OpenRouter và đã chạy  npx wrangler secret put OPENROUTER_API_KEY
// Tạo bảng spend_daily, deploy, hỏi 40 câu dev với 2 model (GPT-6 Luna, DeepSeek V4 Flash). Tốn khoảng 0,2 USD (ước tính),
// Worker tự dừng ở trần DAILY_USD_CAP (wrangler.jsonc). Mọi thứ ghi vào measure-log.txt và test/m4.json.
import fs from "node:fs";
import { spawn, spawnSync } from "node:child_process";

process.chdir(new URL(".", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1"));
const MODELS = { luna: "openai/gpt-6-luna", ds: "deepseek/deepseek-v4-flash-0731" };
const LOG = "measure-log.txt";
fs.writeFileSync(LOG, `bắt đầu ${new Date().toISOString()}\n`);
const log = (s) => { console.log(s); fs.appendFileSync(LOG, s + "\n"); };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
function run(cmd, { quiet = false } = {}) {
  log(`\n> ${cmd}`);
  const r = spawnSync(cmd, { shell: true, encoding: "utf8", maxBuffer: 1 << 27, env: { ...process.env, CI: "true" } });
  const out = (r.stdout || "") + (r.stderr || "");
  fs.appendFileSync(LOG, out + `(mã thoát ${r.status})\n`);
  if (!quiet) console.log(out.split("\n").slice(-12).join("\n"));
  return { ok: r.status === 0, out };
}
function stop(msg) { log(`\nDỪNG: ${msg}\nNhắn Claude "lỗi", log nằm ở worker/${LOG}.`); process.exit(1); }
const must = (cmd, opt) => { const r = run(cmd, opt); if (!r.ok) stop(`lệnh lỗi: ${cmd}`); return r; };

const questions = JSON.parse(fs.readFileSync("../experiments/M4/questions.json", "utf8"));

must(`npx wrangler d1 execute legalrag --remote --yes --command "CREATE TABLE IF NOT EXISTS spend_daily(day TEXT PRIMARY KEY, usd REAL)"`, { quiet: true });
if (!must("npx wrangler secret list", { quiet: true }).out.includes("OPENROUTER_API_KEY"))
  stop("Worker chưa có secret. Chạy:  npx wrangler secret put OPENROUTER_API_KEY  (dán khóa vào terminal, không dán vào chat)");
const dep = must("npx wrangler deploy");
const url = dep.out.match(/https:\/\/[^\s]+\.workers\.dev/)?.[0];
if (!url) stop("không thấy URL trong kết quả deploy");
await sleep(15000);

// đọc SSE; first_ms = lúc chữ trả lời đầu tiên hiện ra, final_ms = lúc có kết quả đã kiểm trích dẫn
async function ask(tag, q) {
  const t0 = performance.now(), now = () => Math.round(performance.now() - t0);
  const out = { status: 0, first_ms: null, final_ms: null, streamed: "" };
  try {
    const res = await fetch(`${url}/ask/${tag}`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ q, model: MODELS[tag] }), signal: AbortSignal.timeout(150000) });
    out.status = res.status;
    if (res.status !== 200) { out.error = (await res.text()).slice(0, 300); return out; }
    let buf = "";
    for await (const chunk of res.body.pipeThrough(new TextDecoderStream())) {
      buf += chunk;
      let at;
      while ((at = buf.indexOf("\n\n")) >= 0) {
        const part = buf.slice(0, at); buf = buf.slice(at + 2);
        const event = /^event: (.*)$/m.exec(part)?.[1];
        const data = JSON.parse(/^data: (.*)$/m.exec(part)[1]);
        if (event === "delta") { out.first_ms ??= now(); out.streamed += data.text; }
        else if (event === "final") { out.final_ms = now(); out.final = data; }
        else if (event === "cost") out.cost = data;
        else if (event === "error") out.error = data.error;
      }
    }
    if (!out.final) out.error ??= "luồng bị cắt trước khi có kết quả";
  } catch (e) { out.error = String(e?.message ?? e); }
  return out;
}

log("\nThử 1 câu mỗi model...");
for (const tag of Object.keys(MODELS)) {
  let r;
  for (const item of questions.slice(0, 5)) { // câu bị cổng từ chối thì không gọi LLM, thử câu kế
    r = await ask(tag, item.q);
    if (r.error || r.cost?.calls?.length) break;
  }
  log(`${tag}: ${r.error ? `LỖI ${r.status} ${r.error}` : `ok, ${r.final_ms} ms, ${(r.cost?.usd ?? 0).toFixed(5)} USD, nhà cung cấp ${r.cost?.calls?.[0]?.provider}`}`);
  if (r.error) stop(`model ${MODELS[tag]} chưa chạy được`);
}

const tailFd = fs.openSync("tail.json", "w");
const tail = spawn("npx wrangler tail legalrag --format json", { shell: true, stdio: ["ignore", tailFd, "ignore"], detached: process.platform !== "win32" });
await sleep(10000);
const rows = [];
let spent = 0;
for (const [i, item] of questions.entries()) {
  for (const tag of i % 2 ? ["ds", "luna"] : ["luna", "ds"]) {
    const r = await ask(tag, item.q);
    rows.push({ tag, ...item, ...r });
    spent += r.cost?.usd ?? 0;
    log(`${i + 1}/${questions.length} ${tag.padEnd(4)} ${r.error ? `LỖI ${r.status} ${r.error.slice(0, 80)}` : `${r.final_ms} ms${r.final.pass2 ? " (lượt 2)" : ""}${r.final.abstain ? " (từ chối)" : ""}`}  | tổng ${spent.toFixed(4)} USD`);
    fs.writeFileSync("test/m4.json", JSON.stringify({ models: MODELS, rows }));
    if (r.status === 429) break;
  }
  if (rows.at(-1).status === 429) { log("chạm trần chi tiêu, dừng hỏi"); break; }
}
await sleep(10000);
if (process.platform === "win32") spawnSync(`taskkill /pid ${tail.pid} /T /F`, { shell: true });
else try { process.kill(-tail.pid); } catch {}

const pct = (a, p) => a.length ? [...a].sort((x, y) => x - y)[Math.min(a.length - 1, Math.floor(p * a.length))] : "-";
const pp = (a) => `${pct(a, 0.5)}/${pct(a, 0.95)}`;
log("\n=== Tóm tắt (p50/p95; thời gian đo từ máy này) ===");
for (const tag of Object.keys(MODELS)) {
  const all = rows.filter((r) => r.tag === tag), ok = all.filter((r) => r.final && !r.error);
  const calls = ok.flatMap((r) => r.cost?.calls ?? []);
  log(`${MODELS[tag]}: ok ${ok.length}/${all.length} | từ chối ${ok.filter((r) => r.final.abstain).length} | lượt 2 ${ok.filter((r) => r.final.pass2).length} | JSON hỏng ${calls.filter((c) => !c.parsed).length}/${calls.length}`);
  log(`   có chữ đầu ms ${pp(ok.filter((r) => r.first_ms).map((r) => r.first_ms))} | xong ms ${pp(ok.map((r) => r.final_ms))} | USD/câu ${(ok.reduce((s, r) => s + (r.cost?.usd ?? 0), 0) / (ok.length || 1)).toFixed(5)}`);
}
const jev = rows.map((r) => r.final?.jev).filter(Boolean);
log(`Jev: n ${jev.length} | ms ${pp(jev.map((j) => j.ms))} | lỗi/quá 3 s ${jev.filter((j) => j.error).length} | gắn cờ ${jev.filter((j) => j.flag).length}`);
log("\n=== CPU trên Cloudflare ===");
run("node ../spike/cpu_report.mjs tail.json");
log(`\nXONG. Nhắn "xong" cho Claude (kết quả: worker/${LOG}, worker/test/m4.json).`);
process.exit(0);
