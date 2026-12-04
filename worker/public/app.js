// Phần dùng chung cho trang chủ (/) và trang đọc văn bản (/doc).
// Quy tắc: mọi chữ từ máy chủ chỉ vào DOM qua textContent, không bao giờ qua innerHTML.

export function el(tag, text, cls) {
  const e = document.createElement(tag);
  if (text) e.textContent = text;
  if (cls) e.className = cls;
  return e;
}

// biểu tượng SVG lấy từ bộ <symbol id="i-..."> đặt sẵn trong HTML; luôn đi kèm chữ nên ẩn với trình đọc màn hình
const SVG = "http://www.w3.org/2000/svg";
export function icon(name, cls = "i") {
  const s = document.createElementNS(SVG, "svg"), u = document.createElementNS(SVG, "use");
  s.setAttribute("class", cls);
  s.setAttribute("aria-hidden", "true");
  u.setAttribute("href", `#i-${name}`);
  s.append(u);
  return s;
}

// dạng không dấu để tìm kiếm: "Nghị định" và "nghi dinh" khớp nhau
export const plain = (s) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/đ/gi, "d").toLowerCase();

const cache = {};
const getJSON = (url) => (cache[url] ||= fetch(url).then((r) => {
  if (!r.ok) throw new Error(url);
  return r.json();
}).catch((e) => { delete cache[url]; throw e; }));
export const loadDocs = () => getJSON("/api/docs");
export const loadSamples = () => getJSON("/samples.json").catch(() => ({}));

// "head" = số hiệu + LOẠI VĂN BẢN + trích yếu; tách loại ra để lọc
const TYPES = /^(QUYẾT ĐỊNH|NGHỊ ĐỊNH|NGHỊ QUYẾT|THÔNG TƯ|THÔNG BÁO|CÔNG ĐIỆN|KẾ HOẠCH|CHỈ THỊ|HƯỚNG DẪN|LUẬT)(?=\s|$)\s*/;
export function describe(d) {
  const rest = d.head.startsWith(d.so_hieu) ? d.head.slice(d.so_hieu.length).trim() : d.head;
  const m = TYPES.exec(rest);
  return {
    type: m ? m[1][0] + m[1].slice(1).toLowerCase() : "Khác",
    title: m && m[1] !== "LUẬT" ? rest.slice(m[0].length) || rest : rest,
    merged: d.so_hieu.includes("VBHN"), // văn bản hợp nhất
  };
}

export const refLabel = (r) => [r.doc_number, r.appendix || r.article || r.section, r.appendix && r.section, r.clause, r.row].filter(Boolean).join(" › ");
// phần sau số hiệu, ví dụ "Điều 5 › Khoản 3"
const refPlace = (r) => [r.appendix || r.article || r.section, r.appendix && r.section, r.clause, r.row].filter(Boolean).join(" › ");

export function refLink(ref, quote) {
  const u = new URLSearchParams({ d: ref.doc_number });
  if (ref.article) u.set("a", ref.article);
  if (ref.path) u.set("p", ref.path);
  return `/doc?${u}${quote ? "#q=" + encodeURIComponent(quote) : ""}`;
}

// Turnstile: chỉ bật khi máy chủ cấp sitekey; mỗi mã chỉ dùng cho một câu hỏi
let sitekey = "", widget = null, turnstileStarted = false;
export function initTurnstile(box) {
  if (turnstileStarted) return;
  turnstileStarted = true;
  fetch("/api/config").then((r) => r.json()).then((c) => {
    if (!c.turnstile_sitekey) return;
    sitekey = c.turnstile_sitekey;
    box.hidden = false;
    window.onTurnstile = () => { widget = window.turnstile.render(box, { sitekey }); };
    const s = el("script");
    s.src = "https://challenges.cloudflare.com/turnstile/v0/api.js?onload=onTurnstile&render=explicit";
    document.head.append(s);
  }).catch(() => {});
}

const calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
const seconds = (ms) => (ms / 1000).toLocaleString("vi-VN", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
let uid = 0;

// Khung câu trả lời: dựng bằng JS một lần, các trạng thái chỉ bật/tắt từng phần
function buildCard() {
  const id = `qa${++uid}`;
  const p = {
    root: el("article", "", "qa"),
    q: el("h2", "", "qa-q"),
    status: el("div", "", "qa-status"),
    statusText: el("span", "", "qa-status-text"),
    clock: el("span", "", "clock"),
    skeleton: el("div", "", "skeleton"),
    verdict: el("p", "", "verdict"),
    verdictText: el("span"),
    notices: el("ul", "", "notices"),
    answer: el("div", "", "qa-answer"),
    partial: el("p", "", "callout warn"),
    error: el("div", "", "callout bad"),
    errorText: el("p"),
    retry: el("button", "", "btn"),
    foot: el("footer", "", "qa-foot"),
    note: el("p", "Đối chiếu chỉ xác nhận đoạn trích có nguyên văn trong văn bản, không xác nhận câu trả lời đúng hay văn bản còn hiệu lực. Hãy đọc văn bản gốc trước khi dùng.", "qa-note"),
    meta: el("p", "", "qa-meta"),
    again: el("button", "", "btn ghost"),
  };
  p.q.id = `${id}-q`;
  p.root.setAttribute("aria-labelledby", p.q.id);
  // vùng thông báo trạng thái cho trình đọc màn hình; đồng hồ đếm giây không đọc lên
  const live = el("span", "", "qa-live");
  live.setAttribute("role", "status");
  live.append(p.statusText);
  p.clock.setAttribute("aria-hidden", "true");
  p.status.append(el("span", "", "spinner"), live, p.clock);
  p.skeleton.setAttribute("aria-hidden", "true");
  p.skeleton.append(el("span"), el("span"), el("span"));
  p.verdict.append(icon("check"), p.verdictText);
  p.partial.append(icon("alert"), el("span", "Chưa đủ căn cứ cho toàn bộ câu hỏi. Hãy đọc kỹ phần câu trả lời nói còn thiếu."));
  p.retry.type = p.again.type = "button";
  p.retry.append(icon("refresh"), el("span", "Thử lại"));
  p.again.append(icon("pen"), el("span", "Hỏi câu khác"));
  p.error.setAttribute("role", "alert");
  const errBody = el("div", "", "callout-body");
  errBody.append(p.errorText, p.retry);
  p.error.append(icon("alert"), errBody);

  const head = el("header", "", "qa-head");
  head.append(el("p", "Câu hỏi", "qa-label"), p.q);
  p.groups = {};
  const groups = [
    ["cites", "Đoạn trích nguyên văn làm căn cứ", "Bấm vào một đoạn trích để mở văn bản gốc, đoạn đó được tô vàng."],
    ["support", "Điều liên quan trong cùng văn bản", ""],
    ["nearest", "Văn bản gần nhất, bạn có thể tự đọc", ""],
  ];
  const sections = groups.map(([key, title, hint]) => {
    const s = el("section", "", `qa-group ${key}`), list = el("ol", "", "qa-list"), h = el("h3", title);
    list.id = `${id}-${key}`;
    h.id = `${list.id}-h`;
    s.setAttribute("aria-labelledby", h.id);
    s.append(h);
    if (hint) s.append(el("p", hint, "qa-hint"));
    s.append(list);
    p.groups[key] = { s, list };
    return s;
  });
  p.foot.append(p.note, p.meta, p.again);
  p.root.append(head, p.status, p.skeleton, p.verdict, p.notices, p.answer, p.partial, p.error, ...sections, p.foot);
  p.root.hidden = true;
  return p;
}

function citeItem(ref, quotes) {
  const li = el("li", "", "cite"), head = el("a", "", "cite-ref");
  head.href = refLink(ref, quotes[0]);
  head.append(el("span", ref.doc_number, "cite-doc"), el("span", refPlace(ref) || "Mở văn bản", "cite-place"), icon("arrow-right", "i cite-go"));
  li.append(head);
  for (const q of quotes) {
    const a = el("a", "", "quote");
    a.href = refLink(ref, q);
    a.append(el("span", q, "quote-text"), el("span", "Mở tại đoạn này", "quote-go"), el("span", "Đang được tô trong văn bản", "quote-now"));
    li.append(a);
  }
  return li;
}

// cảnh báo hiệu lực. Luật trích quan hệ đo được 55/60 (chưa đạt 95%) nên chỉ nói "có dòng nhắc", không khẳng định,
// và luôn mở sẵn dòng nguyên văn để người đọc tự kiểm
function noticeItem(n) {
  const li = el("li", "", "callout warn"), body = el("div", "", "notice-body"), link = el("a", n.by);
  link.href = refLink({ doc_number: n.by, article: n.kind === "amended" ? n.article : "" });
  const head = el("p", "", "notice-head");
  if (n.kind === "amended") head.append(link, ` ${n.article} có chú thích sửa đổi, bãi bỏ liên quan đến ${n.target}.`);
  else head.append("Có thể cần chú ý: ", link, ` có dòng nhắc việc bãi bỏ hoặc thay thế liên quan đến số ${n.target}.`);
  const more = el("details"), sum = el("summary", "Dòng nguyên văn");
  more.open = n.kind === "repealed";
  more.append(sum, el("blockquote", n.source, "notice-src"));
  body.append(head, more, el("p", n.kind === "repealed"
    ? "Hệ thống tự dò, có thể sai. Hãy đọc dòng nguyên văn; số hiệu có thể trùng giữa các cơ quan, địa phương."
    : "Hệ thống tự dò, hãy đối chiếu trong văn bản.", "qa-hint"));
  li.append(icon("alert"), body);
  return li;
}

function docItem(so) {
  const li = el("li", "", "near"), a = el("a", "", "near-link"), t = el("span", "", "near-title");
  a.href = refLink({ doc_number: so });
  a.append(el("span", so, "near-no"), t, icon("arrow-right", "i near-go"));
  li.append(a);
  return { li, t };
}

/**
 * Gắn luồng hỏi vào một form có sẵn trong HTML.
 * out: nơi đặt khung trả lời. onCite(url): trả về true nếu trang tự xử lý liên kết trích dẫn.
 * onState(state): "busy" | "done" | "error", để trang báo ở chỗ khác (ví dụ tab trên điện thoại).
 * prefill: chữ đặt lại vào ô sau khi gửi (câu hỏi đã gửi hiện ở đầu khung trả lời, không lặp trong ô).
 */
export function asker(form, out, { onCite, onFinal, onState, prefill = "" } = {}) {
  const box = form.querySelector("textarea"), send = form.querySelector("[type=submit]"), count = form.querySelector(".count");
  const sendText = send.querySelector("span"), sendIdle = sendText.textContent;
  const err = form.querySelector(".field-error");
  const p = buildCard();
  out.replaceChildren(p.root);
  let timer = 0, started = 0, lastQ = "";

  const setStatus = (text) => { p.statusText.textContent = text || ""; p.status.hidden = !text; };
  const fill = (key, items) => { p.groups[key].list.replaceChildren(...items); p.groups[key].s.hidden = !items.length; };
  const stopClock = () => { clearInterval(timer); p.clock.textContent = ""; };
  const verdict = (kind, text) => {
    p.verdict.hidden = !kind;
    p.verdict.className = `verdict ${kind || ""}`;
    p.verdict.querySelector("use").setAttribute("href", kind === "ok" ? "#i-check" : kind === "none" ? "#i-info" : "#i-alert");
    p.verdictText.textContent = text || "";
  };
  const busy = (on) => {
    send.disabled = on;
    send.classList.toggle("is-busy", on);
    sendText.textContent = on ? "Đang trả lời…" : sendIdle;
    p.root.setAttribute("aria-busy", String(on));
  };

  function reset(q) {
    p.root.hidden = false;
    p.root.className = "qa";
    p.q.textContent = q;
    setStatus("");
    p.answer.textContent = "";
    p.meta.textContent = "";
    p.notices.replaceChildren();
    p.skeleton.hidden = true;
    p.partial.hidden = p.error.hidden = p.foot.hidden = true;
    verdict("");
    for (const key in p.groups) fill(key, []);
  }

  function fail(text, canRetry = true) {
    stopClock();
    setStatus("");
    p.skeleton.hidden = true;
    p.root.classList.remove("pending", "streaming");
    p.root.classList.add("failed");
    p.errorText.textContent = text;
    p.retry.hidden = !canRetry; // hết lượt trong ngày: thử lại cũng vô ích
    p.error.hidden = false;
    // trả câu hỏi về ô để sửa lại, nếu người dùng chưa gõ câu mới
    if (lastQ && (box.value === prefill || !box.value.trim())) { box.value = lastQ; counter(); }
    onState?.("error");
  }

  // vẽ kết quả cuối; cũng dùng để khôi phục câu trả lời đã lưu
  function show(q, f, ms) {
    reset(q);
    p.root.classList.add("done");
    p.root.classList.toggle("abstain", !!f.abstain);
    p.answer.textContent = f.abstain
      ? "Chưa tìm thấy căn cứ đủ chắc chắn trong kho văn bản hiện có để trả lời câu hỏi này. Bạn có thể hỏi cụ thể hơn, ghi rõ số hiệu văn bản trong câu hỏi, hoặc tự đọc các văn bản gần nhất bên dưới."
      : f.answer;
    p.partial.hidden = !f.partial;
    p.notices.replaceChildren(...(f.notices || []).map(noticeItem));
    const groups = new Map();
    for (const { ref, quote } of f.quotes || []) {
      const key = JSON.stringify(ref);
      if (!groups.has(key)) groups.set(key, { ref, quotes: [] });
      groups.get(key).quotes.push(quote);
    }
    fill("cites", [...groups.values()].map((g) => citeItem(g.ref, g.quotes)));
    // căn cứ phụ: chỉ của văn bản đã được trích, bỏ các Điều đã hiện ở trên
    const cited = new Set((f.cited_refs || []).map((r) => r.doc_number));
    const shown = new Set((f.cited_refs || []).map((r) => `${r.doc_number}|${r.article}`));
    fill("support", (f.support_refs || []).filter((r) => cited.has(r.doc_number) && !shown.has(`${r.doc_number}|${r.article}`)).map((r) => citeItem(r, [])));
    fill("nearest", (f.nearest || []).map((n) => {
      const { li, t } = docItem(n);
      loadDocs().then((docs) => {
        const d = docs.find((x) => x.so_hieu === n);
        if (d) { const i = describe(d); t.textContent = plain(i.title).startsWith(plain(i.type)) ? i.title : `${i.type}: ${i.title}`; }
      }).catch(() => {});
      return li;
    }));
    const nq = (f.quotes || []).length;
    if (f.abstain) verdict("none", "Chưa đủ căn cứ để trả lời");
    else if (f.partial) verdict("part", nq ? `Trả lời một phần · đã đối chiếu ${nq} đoạn trích` : "Trả lời một phần");
    else if (nq) verdict("ok", `Đã đối chiếu nguyên văn ${nq} đoạn trích`);
    else verdict("part", "Câu trả lời không kèm đoạn trích");
    p.meta.textContent = ms ? `Trả lời sau ${seconds(ms)} giây.` : "";
    p.note.hidden = f.abstain || !nq;
    p.foot.hidden = false;
  }

  async function ask(q) {
    lastQ = q;
    reset(q);
    p.root.classList.add("pending");
    p.skeleton.hidden = false;
    started = performance.now();
    clearInterval(timer);
    const tick = () => { p.clock.textContent = `${seconds(performance.now() - started)} giây`; };
    tick();
    timer = setInterval(tick, 100);
    setStatus("Đang tìm văn bản liên quan…");
    onState?.("busy");
    box.value = prefill; counter();
    p.root.scrollIntoView({ block: "start", behavior: calm() ? "auto" : "smooth" });
    const token = sitekey && window.turnstile ? window.turnstile.getResponse(widget) : undefined;
    if (sitekey && !token) return fail("Ô xác minh chưa xong. Đợi ô xác minh hiện dấu tích rồi bấm Thử lại.");
    const res = await fetch("/ask", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ q, token }) });
    if (!res.ok) {
      const msg = (await res.json().catch(() => null))?.error;
      return fail(msg || (res.status === 429 ? "Đã hết lượt hỏi hôm nay (tối đa 30 câu mỗi ngày). Hãy quay lại vào ngày mai." : "Máy chủ đang bận. Hãy thử lại sau ít phút."), res.status !== 429);
    }
    let buf = "", finished = false;
    const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += value;
      let at;
      while ((at = buf.indexOf("\n\n")) >= 0) {
        const part = buf.slice(0, at);
        buf = buf.slice(at + 2);
        const event = /^event: (.*)$/m.exec(part)?.[1];
        const data = JSON.parse(/^data: (.*)$/m.exec(part)?.[1] ?? "{}");
        if (event === "delta") {
          p.skeleton.hidden = true;
          p.root.classList.add("streaming");
          setStatus("Đang viết câu trả lời và kiểm tra trích dẫn…");
          p.answer.textContent += data.text;
        } else if (event === "status") {
          if (data.clear) p.answer.textContent = ""; // lượt sau thay câu đã hiện
          setStatus(data.message.charAt(0).toUpperCase() + data.message.slice(1));
        } else if (event === "final") {
          finished = true;
          const ms = performance.now() - started;
          stopClock(); setStatus("");
          show(q, data, ms);
          onFinal?.(q, data);
          onState?.("done");
        } else if (event === "error") { finished = true; fail(data.error); }
      }
    }
    if (!finished) fail("Kết nối bị ngắt trước khi có kết quả. Bấm Thử lại để gửi lại câu hỏi.");
  }

  async function submit(q) {
    if (send.disabled) return;
    if (!q) {
      if (err) { err.hidden = false; box.setAttribute("aria-invalid", "true"); }
      box.focus();
      return;
    }
    busy(true);
    try { await ask(q); }
    catch { fail("Không kết nối được máy chủ. Kiểm tra mạng rồi bấm Thử lại."); }
    finally {
      busy(false);
      if (sitekey && window.turnstile) window.turnstile.reset(widget);
    }
  }

  // ô câu hỏi tự cao theo nội dung (giới hạn chiều cao trong CSS)
  const grow = () => { box.style.height = "auto"; box.style.height = `${box.scrollHeight + 2}px`; };
  const counter = () => {
    if (count) {
      count.textContent = `${box.value.length}/${box.maxLength}`;
      count.classList.toggle("near", box.value.length > box.maxLength * 0.9);
    }
    if (err && box.value.trim()) { err.hidden = true; box.removeAttribute("aria-invalid"); }
    grow();
  };
  box.addEventListener("input", counter);
  box.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); form.requestSubmit(); } });
  form.addEventListener("submit", (e) => { e.preventDefault(); submit(box.value.trim()); });
  p.retry.addEventListener("click", () => submit(lastQ));
  const api = {
    show,
    card: p.root,
    set(q) { box.value = q; counter(); },
    ask(q) { box.value = q; counter(); return submit(q); },
    focus(select = false) {
      box.focus({ preventScroll: true });
      box.scrollIntoView({ block: "nearest" });
      if (select) box.select(); else box.setSelectionRange(box.value.length, box.value.length);
    },
  };
  p.again.addEventListener("click", () => api.focus(true));
  out.addEventListener("click", (e) => {
    const a = e.target.closest("a[href^='/doc?']");
    if (!a || !onCite || e.button || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    if (!onCite(new URL(a.href, location.href))) return;
    e.preventDefault();
    // đoạn trích đang được tô trong văn bản bên cạnh
    for (const q of out.querySelectorAll("[aria-current]")) q.removeAttribute("aria-current");
    a.setAttribute("aria-current", "true");
  });
  counter();
  return api;
}
