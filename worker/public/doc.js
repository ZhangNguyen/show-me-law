import { fold, findQuote, domText, markRanges } from "./highlight.js";
import { el, describe, loadSamples, asker, initTurnstile } from "./app.js";

const $ = (id) => document.getElementById(id);
const so = new URLSearchParams(location.search).get("d");
const side = matchMedia("(min-width: 960px)"); // khung hỏi nằm cạnh văn bản
const rail = matchMedia("(min-width: 1280px)"); // mục lục là cột cố định bên trái
const calm = matchMedia("(prefers-reduced-motion: reduce)");
let doc, source, headings = [], headObserver;

// source: chữ của bản dựng từ file Word (/vanban/<tên>.htm do ingest/render.py tạo, đã lọc thẻ an toàn)
const HEADING = /^(Điều\s+\d+[a-zđ]?\.|Chương\s+[IVXLC\d]+\b|Mục\s+\d+\b|PHỤ LỤC|Phụ lục\s+[IVXLC\d]+\b)/;
const clean = (t) => t.normalize("NFC").replace(/\s+/g, " ").trim();

function target() {
  const params = new URLSearchParams(location.search);
  const article = params.get("a"), path = (params.get("p") || "").split("›").pop().trim();
  const starts = (h, s) => s && clean(h.textContent).startsWith(s);
  return headings.find((h) => article && starts(h, `${article}.`)) || headings.find((h) => starts(h, path));
}

// --- điện thoại: hai màn "Văn bản" và "Hỏi đáp", chuyển bằng thanh dưới; vị trí đọc văn bản được giữ nguyên
function setView(view) {
  document.body.dataset.view = view;
  for (const b of document.querySelectorAll("#tabbar [data-to]")) b.setAttribute("aria-pressed", String(b.dataset.to === view));
  if (view === "ask") { $("tab-dot").hidden = true; $("pane").scrollTop = 0; }
}

// chờ phông chữ và bố cục ổn định rồi mới cuộn, để đoạn được tô nằm giữa màn hình
const frames = () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
async function settle() {
  await Promise.race([document.fonts?.ready, new Promise((r) => setTimeout(r, 1200))]);
  await frames();
}

// vẽ văn bản theo URL hiện tại: ?a=Điều&p=đường dẫn#q=đoạn trích
async function render() {
  const quote = new URLSearchParams(location.hash.slice(1)).get("q");
  const body = $("body");
  const paper = source.cloneNode(true);
  body.replaceChildren(paper);
  headings = [...paper.querySelectorAll("p, h1, h2, h3, h4")].filter((p) => HEADING.test(clean(p.textContent)));
  const heading = target();
  const map = domText(paper);
  let marks = [];
  if (quote) {
    const folded = fold(map.text);
    const from = heading ? map.nodes.find((n) => heading.contains(n.node))?.start ?? 0 : 0;
    // tìm từ đúng Điều được trích trước, không thấy thì tìm cả văn bản
    marks = findQuote(folded, quote, from) || findQuote(folded, quote) || [];
  }
  $("notice").hidden = !quote || marks.length > 0;
  $("notice").textContent = "Không tô được đoạn trích trong nguyên văn; đang hiện mục được dẫn.";
  $("jump").hidden = !marks.length;
  buildToc(marks.map(([x]) => map.nodes.findLast((n) => n.start <= x)?.node));
  markRanges(map, marks);
  const first = paper.querySelector("mark") || heading;
  if (!first) return;
  await settle();
  first.scrollIntoView({ block: first.tagName === "MARK" ? "center" : "start" });
}

function buildToc(hitNodes) {
  // mục chứa đoạn được tô = tiêu đề cuối cùng đứng trước nó
  const hits = new Set(hitNodes.filter(Boolean).map((n) => headings.filter((h) => h.contains(n) || h.compareDocumentPosition(n) & Node.DOCUMENT_POSITION_FOLLOWING).pop()));
  const items = headings.map((h) => {
    const text = clean(h.textContent), li = el("li", "", /^Điều/.test(text) ? "lvl-2" : "lvl-1");
    const link = el("a", text.slice(0, 160));
    link.href = "#";
    if (hits.has(h)) {
      li.classList.add("hit");
      link.append(el("span", ", có đoạn được tô", "sr"));
    }
    link.addEventListener("click", (e) => {
      e.preventDefault(); // giữ #q trên URL để không mất phần tô
      if ($("toc-dialog").open) $("toc-dialog").close();
      h.scrollIntoView({ block: "start", behavior: calm.matches ? "auto" : "smooth" });
    });
    li.append(link);
    return li;
  });
  $("toc").replaceChildren(...items);
  $("toc-rail").hidden = !items.length;
  $("toc-open").hidden = !items.length;
}

// --- mục lục: cột trái trên màn rất rộng, hộp thoại trên màn nhỏ hơn (dùng chung một danh sách)
function placeToc() {
  if (rail.matches) {
    if ($("toc-dialog").open) $("toc-dialog").close();
    $("toc-rail").append($("toc-nav"));
  }
}
$("toc-open").addEventListener("click", () => {
  $("toc-slot").append($("toc-nav"));
  $("toc-dialog").showModal();
  ($("toc-nav").querySelector(".hit a") || $("toc-nav").querySelector("a"))?.focus();
  $("toc-nav").querySelector(".hit")?.scrollIntoView({ block: "center" });
});
$("toc-close").addEventListener("click", () => $("toc-dialog").close());
$("toc-dialog").addEventListener("click", (e) => { if (e.target === e.currentTarget) e.currentTarget.close(); }); // bấm ra ngoài để đóng
$("toc-dialog").addEventListener("close", () => { $("toc-rail").append($("toc-nav")); $("toc-open").focus({ preventScroll: true }); });
rail.addEventListener("change", placeToc);

// --- khung hỏi về văn bản đang đọc
function setupAsk(samples) {
  const qa = asker($("form"), $("out"), {
    onCite(url) {
      if (url.searchParams.get("d") !== doc.so_hieu) return false; // văn bản khác: mở trang mới
      history.pushState(null, "", url.pathname + url.search + url.hash);
      if (!side.matches) setView("doc");
      render();
      return true;
    },
    prefill: `Theo ${doc.so_hieu}, `,
    onState(state) {
      document.body.classList.add("has-answer");
      if (state !== "busy" && !side.matches && document.body.dataset.view !== "ask") $("tab-dot").hidden = false;
    },
  });
  qa.set(`Theo ${doc.so_hieu}, `);
  initTurnstile(document.querySelector("#pane .turnstile"));

  // câu hỏi mẫu chỉ ở khung hỏi, không chen lên trên văn bản; bấm là hỏi luôn
  const list = samples[doc.so_hieu] || [];
  $("try").hidden = !list.length;
  $("try-list").replaceChildren(...list.map((q) => {
    const li = el("li"), b = el("button", "", "sample");
    b.type = "button";
    b.append(el("span", q, "sample-q"));
    b.addEventListener("click", () => qa.ask(q));
    li.append(b);
    return li;
  }));
  for (const b of document.querySelectorAll("#tabbar [data-to]")) b.addEventListener("click", () => setView(b.dataset.to));
  $("pane").hidden = false;
  $("tabbar").hidden = false;
}

function missing(title, text) {
  $("no").textContent = title;
  $("title").textContent = text;
  $("missing").hidden = false;
  $("paper").hidden = true;
  document.body.classList.add("no-doc");
}

async function main() {
  if (!so) return location.replace("/#van-ban");
  const res = await fetch(`/api/doc?${new URLSearchParams({ so_hieu: so })}`);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) return missing("Không tìm thấy văn bản", `${data.error || "Máy chủ không trả về văn bản"} (${so}). Hãy chọn văn bản khác trong danh mục.`);
  doc = data;
  const info = describe(doc);
  $("no").textContent = $("bar-no").textContent = doc.so_hieu;
  $("type").textContent = info.type;
  $("type").hidden = false;
  $("merged").hidden = !info.merged;
  $("title").textContent = info.title;
  $("pane-sub").textContent = `${doc.so_hieu} · ${info.type}`;
  document.title = `${doc.so_hieu}, ${info.type.toLowerCase()} | LegalRAG`;

  // bản dựng giống file Word; tên file trùng tên .docx
  const page = await fetch(`/vanban/${encodeURIComponent(doc.file.replace(/\.docx$/i, ""))}.htm`);
  if (!page.ok) throw new Error("thiếu bản dựng");
  source = el("div", "", "word");
  source.append(...new DOMParser().parseFromString(await page.text(), "text/html").body.childNodes);
  for (const t of source.querySelectorAll("table")) { // bảng rộng cuộn ngang trong khung, không làm tràn trang
    if (t.parentElement.closest("table")) continue;
    const box = el("div", "", "table-box");
    t.replaceWith(box);
    box.append(t);
  }
  $("source-note").hidden = false;
  if (doc.repeals?.length) { // thu gọn sẵn để không đẩy văn bản xuống
    $("repeals").hidden = false;
    $("repeals-sum").textContent = `Dòng nhắc việc bãi bỏ, thay thế văn bản khác (${doc.repeals.length}, tự dò, có thể sai)`;
    $("repeals-list").replaceChildren(...doc.repeals.map((r) => {
      const li = el("li");
      li.append(el("strong", r.target), el("p", r.source, "notice-src"));
      return li;
    }));
  }
  $("doc-bar").hidden = false;
  // số hiệu trên thanh dính chỉ hiện khi phần đầu trang đã cuộn khỏi màn hình
  headObserver = new IntersectionObserver(([e]) => $("doc-bar").classList.toggle("stuck", !e.isIntersecting));
  headObserver.observe($("no"));
  $("jump").addEventListener("click", () => document.querySelector("#body mark")?.scrollIntoView({ block: "center", behavior: calm.matches ? "auto" : "smooth" }));
  window.addEventListener("hashchange", render);
  window.addEventListener("popstate", render);
  setupAsk(await loadSamples());
  placeToc();
  await render(); // sau cùng: khung hỏi đã chiếm chỗ thì cuộn mới đúng đoạn
}

main().catch(() => missing("Không tải được văn bản", "Kiểm tra kết nối mạng rồi tải lại trang."));
