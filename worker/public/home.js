import { el, icon, plain, describe, loadDocs, loadSamples, asker, initTurnstile } from "./app.js";

const $ = (id) => document.getElementById(id);

// --- hai màn trên điện thoại: hỏi đáp (/) và danh mục văn bản (/#van-ban); màn rộng hiện cả hai cạnh nhau
const wide = matchMedia("(min-width: 960px)");
function route() {
  const docs = /^#(van-ban|so-van-ban)$/.test(location.hash); // #so-van-ban: địa chỉ cũ
  document.body.dataset.view = docs ? "docs" : "ask";
  for (const a of document.querySelectorAll("[data-nav]")) {
    if (a.dataset.nav === document.body.dataset.view) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  }
  if (docs) {
    if (!wide.matches) window.scrollTo(0, 0);
    $("search").focus({ preventScroll: !wide.matches });
  }
}
window.addEventListener("hashchange", route);
route();

// --- hỏi đáp; câu trả lời gần nhất được giữ trong tab để quay lại từ trang văn bản không bị mất
const LAST = "legalrag:last";
const qa = asker($("form"), $("out"), {
  onFinal: (q, f) => { try { sessionStorage.setItem(LAST, JSON.stringify({ q, f })); } catch {} },
  onState: () => { document.body.classList.add("has-answer"); },
  prefill: "",
});
initTurnstile(document.querySelector("#form .turnstile"));
try {
  const last = JSON.parse(sessionStorage.getItem(LAST));
  if (last) { qa.show(last.q, last.f); document.body.classList.add("has-answer"); }
} catch {}

// --- câu hỏi mẫu: mỗi lần lấy 3 câu của 3 văn bản khác nhau
let samples = {};
function shuffle() {
  const keys = Object.keys(samples);
  $("samples").hidden = !keys.length;
  const pick = keys.sort(() => Math.random() - 0.5).slice(0, 3);
  $("sample-list").replaceChildren(...pick.map((so) => {
    const list = samples[so], q = list[Math.floor(Math.random() * list.length)];
    const li = el("li"), b = el("button", "", "sample");
    b.type = "button";
    b.append(el("span", q, "sample-q"), el("span", `Câu hỏi mẫu của ${so}`, "sample-doc"));
    b.addEventListener("click", () => { qa.ask(q); });
    li.append(b);
    return li;
  }));
}
$("shuffle").addEventListener("click", shuffle);

// --- danh mục: tìm không dấu + lọc theo loại
let rows = [];
function apply() {
  const words = plain($("search").value).split(/\s+/).filter(Boolean), type = $("type").value;
  let n = 0;
  for (const r of rows) {
    r.li.hidden = (type && r.type !== type) || !words.every((w) => r.key.includes(w));
    if (!r.li.hidden) n++;
  }
  $("lib-count").textContent = n === rows.length ? `${rows.length} văn bản` : `Đang hiện ${n} trên ${rows.length} văn bản`;
  $("empty").hidden = n > 0;
}

async function library() {
  const [docs, s] = await Promise.all([loadDocs(), loadSamples()]);
  samples = s;
  shuffle();
  $("n-docs").textContent = docs.length;
  const counts = new Map();
  rows = docs.map((d) => {
    const info = describe(d);
    counts.set(info.type, (counts.get(info.type) || 0) + 1);
    const li = el("li"), a = el("a", "", "doc-row"), top = el("span", "", "doc-row-top");
    a.href = `/doc?${new URLSearchParams({ d: d.so_hieu })}`;
    top.append(el("span", d.so_hieu, "doc-no"), el("span", info.type, "tag"));
    if (info.merged) top.append(el("span", "Hợp nhất", "tag"));
    a.append(top, el("span", info.title, "doc-title"), icon("arrow-right", "i doc-go"));
    li.append(a);
    return { li, type: info.type, key: plain(`${d.head} ${info.type}`) };
  });
  $("docs").replaceChildren(...rows.map((r) => r.li));
  $("type").append(...[...counts].sort((a, b) => b[1] - a[1]).map(([t, n]) => {
    const o = el("option", `${t} (${n})`);
    o.value = t;
    return o;
  }));
  $("type").options[0].textContent = `Tất cả (${docs.length})`;
  apply();
}
$("search").addEventListener("input", apply);
$("type").addEventListener("change", apply);
$("reset").addEventListener("click", () => { $("search").value = ""; $("type").value = ""; apply(); $("search").focus(); });
library().catch(() => {
  $("lib-count").textContent = "Không tải được danh sách văn bản. Tải lại trang để thử lại.";
  $("samples").hidden = true;
});
