// Ban do thu (dung xong bo). Cau hoi can tra loi: pipeline truy van co lot gioi han CPU cua goi Free khong?
// LLM duoc GIA LAP (khong goi OpenRouter). Cac tang: embed -> search -> context -> full (do chong len nhau).
const MODEL = "@cf/baai/bge-m3";
const DELTA = 0.04, NDOC = 3, TOP1 = 5, TOPN = 1, PICK_SL = 2, UNIT_CAP = 6000;

const embed = async (env, texts) => (await env.AI.run(MODEL, { text: texts })).data;
const marks = (n) => Array(n).fill("?").join(",");

export function ftsQuery(q) {
  const words = [...new Set(q.normalize("NFC").toLowerCase().match(/[\p{L}\p{N}_]+/gu) || [])].slice(0, 40);
  return words.map((w) => `"${w}"`).join(" OR ");
}

async function search(env, q, qv, t) {
  let t0 = Date.now();
  const match = ftsQuery(q);
  const [dense, bm] = await Promise.all([
    env.VEC.query(qv, { topK: 50, returnMetadata: "all" }),
    env.DB.prepare(
      "SELECT c.id, c.doc FROM chunks_fts JOIN chunks c ON c.id = chunks_fts.rowid WHERE chunks_fts MATCH ? ORDER BY bm25(chunks_fts) LIMIT 100",
    ).bind(match).all(),
  ]);
  t.search_ms = Date.now() - t0;
  const best = new Map();
  for (const m of dense.matches) if (!best.has(m.metadata.doc)) best.set(m.metadata.doc, m.score);
  const bmRank = new Map();
  for (const r of bm.results) if (!bmRank.has(r.doc)) bmRank.set(r.doc, bmRank.size);
  const fused = new Map();
  const add = (k, r) => fused.set(k, (fused.get(k) || 0) + 1 / (60 + r));
  [...best.keys()].forEach(add);
  [...bmRank.keys()].forEach((k) => add(k, bmRank.get(k)));
  const order = [...fused.keys()].sort((a, b) => fused.get(b) - fused.get(a));
  const s1 = Math.max(0, ...best.values());
  const sel = order.slice(0, 1).concat(order.slice(1, NDOC).filter((k) => (best.get(k) || 0) >= s1 - DELTA || (bmRank.get(k) ?? 99) < 2));
  return { dense: dense.matches, sel, s1, match };
}

async function context(env, s, t) {
  const t0 = Date.now(), blocks = [];
  if (!s.sel.length) return blocks;
  const ids = s.dense.map((m) => Number(m.id));
  const [docs, hits] = await env.DB.batch([
    env.DB.prepare(`SELECT * FROM docs WHERE doc IN (${marks(s.sel.length)})`).bind(...s.sel),
    env.DB.prepare(`SELECT id, doc, dieu FROM chunks WHERE id IN (${marks(ids.length)})`).bind(...ids),
  ]);
  const doc = new Map(docs.results.map((d) => [d.doc, d]));
  const hit = new Map(hits.results.map((h) => [h.id, h]));
  const long = [];
  for (const [j, k] of s.sel.entries()) {
    const d = doc.get(k);
    if (d.full) { blocks.push({ doc: d.so_hieu, label: "toàn văn", text: d.full }); continue; }
    blocks.push({ doc: d.so_hieu, label: "phần đầu", text: d.header });
    const units = [...new Set(ids.map((i) => hit.get(i)).filter((h) => h && h.doc === k).map((h) => h.dieu))];
    long.push({ d, units: units.slice(0, j === 0 ? TOP1 : TOPN) });
  }
  const stmts = [];
  for (const { d, units } of long) {
    for (const u of units) stmts.push({ d, label: u, st: env.DB.prepare("SELECT text FROM chunks WHERE doc = ? AND dieu = ? ORDER BY id").bind(d.doc, u) });
    stmts.push({ d, label: "slice", st: env.DB.prepare("SELECT text FROM slices_fts WHERE slices_fts MATCH ? AND doc = ? ORDER BY bm25(slices_fts) LIMIT ?").bind(s.match, d.doc, PICK_SL) });
  }
  if (stmts.length) {
    const res = await env.DB.batch(stmts.map((x) => x.st));
    res.forEach((r, i) => {
      const { d, label } = stmts[i];
      if (label === "slice") for (const row of r.results) blocks.push({ doc: d.so_hieu, label, text: row.text });
      else blocks.push({ doc: d.so_hieu, label, text: r.results.map((x) => x.text).join("\n").slice(0, UNIT_CAP) });
    });
  }
  t.context_ms = Date.now() - t0;
  return blocks;
}

export const flat = (s) => s.normalize("NFC").replace(/\s+/g, " ").trim().toLowerCase();

// Gia lap phan CPU quanh LLM: ghep prompt, doc stream ~800 su kien SSE, parse JSON, kiem 8 cau trich.
export function fakeLlmAndVerify(q, blocks) {
  const prompt = "Bạn là trợ lý pháp lý.\nCÂU HỎI: " + q + "\n\n" + blocks.map((b, i) => `[B${i}] ${b.doc} | ${b.label}\n${b.text}`).join("\n\n");
  const claims = blocks.slice(0, 8).map((b, i) => ({ block: `B${i}`, quote: b.text.split(/\s+/).slice(5, 20).join(" ") }));
  const answer = JSON.stringify({ answer: "nội dung trả lời ".repeat(125), claims, insufficient: false });
  const step = Math.ceil(answer.length / 800);
  let sse = "";
  for (let i = 0; i < answer.length; i += step) sse += "data: " + JSON.stringify({ choices: [{ delta: { content: answer.slice(i, i + step) } }] }) + "\n\n";
  let out = "";
  for (const line of sse.split("\n")) if (line.startsWith("data: ")) out += JSON.parse(line.slice(6)).choices[0].delta.content;
  const js = JSON.parse(out);
  const norm = new Map();
  let ok = 0;
  for (const c of js.claims) {
    const i = Number(c.block.slice(1));
    if (!norm.has(i)) norm.set(i, flat(blocks[i].text));
    if (norm.get(i).includes(flat(c.quote))) ok++;
  }
  return { prompt_chars: prompt.length, claims: js.claims.length, verified: ok };
}

const cos = (a, b) => {
  let d = 0, x = 0, y = 0;
  for (let i = 0; i < a.length; i++) { d += a[i] * b[i]; x += a[i] * a[i]; y += b[i] * b[i]; }
  return d / Math.sqrt(x * y);
};

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    try {
      if (url.pathname === "/s2") {
        // S2: embed lai 20 chunk bang Workers AI, so voi vector Ollama da nap vao Vectorize
        const from = Number(url.searchParams.get("from") || 0);
        const ids = Array.from({ length: 20 }, (_, i) => from + i * 100);
        const { results } = await env.DB.prepare(`SELECT id, text FROM chunks WHERE id IN (${marks(ids.length)})`).bind(...ids).all();
        const stored = new Map((await env.VEC.getByIds(results.map((r) => String(r.id)))).map((v) => [v.id, v.values]));
        const fresh = await embed(env, results.map((r) => r.text));
        return Response.json({ cos: results.map((r, i) => ({ id: r.id, chars: r.text.length, cos: cos(fresh[i], stored.get(String(r.id))) })) });
      }
      const stage = url.pathname.slice(1);
      if (!["embed", "search", "context", "full"].includes(stage)) return new Response("dùng /embed /search /context /full /s2", { status: 404 });
      const q = String((await req.json()).q || "").slice(0, 1000);
      const t = {}, start = Date.now();
      const done = (extra = {}) => Response.json({ ...t, total_ms: Date.now() - start, ...extra });
      const [qv] = await embed(env, [q]);
      t.embed_ms = Date.now() - start;
      if (stage === "embed") return done();
      const s = await search(env, q, qv, t);
      if (stage === "search") return done({ sel: s.sel, s1: s.s1 });
      const blocks = await context(env, s, t);
      const info = { sel: s.sel, s1: s.s1, blocks: blocks.length, ctx_chars: blocks.reduce((n, b) => n + b.text.length, 0) };
      if (stage === "context") return done(info);
      return done({ ...info, ...fakeLlmAndVerify(q, blocks) });
    } catch (e) {
      return Response.json({ error: String(e && e.message || e) }, { status: 500 });
    }
  },
};
