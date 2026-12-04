// M7 (rút gọn): deploy rồi đo độ trễ 10 câu trên bản thật. Chạy trong thư mục worker:  node m7.mjs
// Tốn khoảng 0,015 USD tiền OpenRouter (ước tính theo lần đo M4), tính vào hạn 30 câu/IP/ngày (dùng 11).
// Kết quả: m7-log.txt và test/m7.json. M7_URL=http://... : bỏ qua deploy, đo thẳng địa chỉ đó (để thử script).
import fs from "node:fs";
import { spawnSync } from "node:child_process";

process.chdir(new URL(".", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1"));
const LOG = "m7-log.txt";
fs.writeFileSync(LOG, `bắt đầu ${new Date().toISOString()}\n`);
const log = (s) => { console.log(s); fs.appendFileSync(LOG, s + "\n"); };
function stop(msg) { log(`\nDỪNG: ${msg}\nNhắn Claude "lỗi", log nằm ở worker/${LOG}.`); process.exit(1); }

let url = process.env.M7_URL;
if (!url) {
  log("> node release.mjs");
  const r = spawnSync("node release.mjs", { shell: true, encoding: "utf8", maxBuffer: 1 << 27, env: { ...process.env, CI: "true" } });
  const out = (r.stdout || "") + (r.stderr || "");
  fs.appendFileSync(LOG, out);
  console.log(out.split("\n").slice(-15).join("\n"));
  if (r.status !== 0) stop("deploy lỗi");
  url = out.match(/https:\/\/[^\s]+\.workers\.dev/)?.[0] ?? stop("không thấy URL trong kết quả deploy");
  await new Promise((ok) => setTimeout(ok, 15000));
}

// đọc SSE; first_ms = chữ trả lời đầu tiên, final_ms = có kết quả đã kiểm trích dẫn
async function ask(q) {
  const t0 = performance.now(), now = () => Math.round(performance.now() - t0);
  const out = { status: 0, first_ms: null, final_ms: null };
  try {
    const res = await fetch(`${url}/ask`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ q }), signal: AbortSignal.timeout(90000) });
    out.status = res.status;
    if (res.status !== 200) { out.error = (await res.text()).slice(0, 300); return out; }
    let buf = "";
    for await (const chunk of res.body.pipeThrough(new TextDecoderStream())) {
      buf += chunk;
      let at;
      while ((at = buf.indexOf("\n\n")) >= 0) {
        const part = buf.slice(0, at); buf = buf.slice(at + 2);
        const event = /^event: (.*)$/m.exec(part)?.[1];
        const data = JSON.parse(/^data: (.*)$/m.exec(part)?.[1] ?? "{}");
        if (event === "delta") out.first_ms ??= now();
        else if (event === "final") { out.final_ms = now(); out.final = data; }
        else if (event === "cost") out.usd = data.usd;
        else if (event === "error") out.error = data.error;
      }
    }
    if (!out.final) out.error ??= "luồng bị cắt trước khi có kết quả";
  } catch (e) { out.error = String(e?.message ?? e); }
  return out;
}

const show = (name, r) => log(`${name}  ${r.status}  chữ đầu ${r.first_ms ?? "-"} ms  xong ${r.final_ms ?? "-"} ms  ` +
  (r.final ? `${r.final.abstain ? "từ chối" : "trả lời"}, ${r.final.quotes?.length ?? 0} trích dẫn, ${r.final.notices?.length ?? 0} cảnh báo` : `LỖI ${r.error}`));

const questions = JSON.parse(fs.readFileSync("../experiments/M4/questions.json", "utf8")).filter((_, i) => i % 4 === 0); // 10 / 40 câu dev, chọn cố định
const rows = [];
for (const [i, x] of questions.entries()) {
  const r = await ask(x.q);
  rows.push({ id: x.id, ...r });
  show(`${String(i + 1).padStart(2)} ${x.id}`, r);
  if (r.status === 403) stop("máy chủ đòi xác minh Turnstile: script không vượt qua được (đúng thiết kế). Hỏi thử trên web thay vì đo bằng script.");
  if (r.status === 429) stop("hết lượt trong ngày hoặc chạm trần chi phí");
}
const m5 = await ask("Quyết định 20/2011/QĐ-UBND của Quảng Trị còn áp dụng không?"); // kiểm cảnh báo M5, không tính vào độ trễ
show("M5 (kiểm cảnh báo)", m5);

const stat = (k) => {
  const v = rows.map((r) => r[k]).filter((n) => n != null).sort((a, b) => a - b);
  if (!v.length) return "-";
  const mid = v.length % 2 ? v[(v.length - 1) / 2] : (v[v.length / 2 - 1] + v[v.length / 2]) / 2;
  return `p50 ${Math.round(mid)} ms, chậm nhất ${v.at(-1)} ms (n=${v.length})`;
};
const done = rows.filter((r) => r.final);
log(`\nXong ${done.length}/${rows.length} câu`);
log(`Chữ đầu: ${stat("first_ms")}`);
log(`Có kết quả: ${stat("final_ms")}`);
log(`Trả lời ${done.filter((r) => !r.final.abstain).length}, từ chối ${done.filter((r) => r.final.abstain).length}; chi phí ${rows.reduce((s, r) => s + (r.usd ?? 0), 0).toFixed(4)} USD`);
log(`Cảnh báo M5: ${m5.final?.notices?.length ? "CÓ" : "KHÔNG thấy"}`);
fs.writeFileSync("test/m7.json", JSON.stringify({ at: new Date().toISOString(), url, rows, m5 }));
log(`\nXONG. Nhắn "xong" cho Claude.`);
