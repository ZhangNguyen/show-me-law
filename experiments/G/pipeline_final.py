r"""Agent G, debate 2: final query pipeline as one runnable script (for the orchestrator's blind holdout).

  python pipeline_final.py --in Q.jsonl --out PRED.jsonl                      # context-only, 0 LLM (default)
  python pipeline_final.py --in Q.jsonl --out PRED.jsonl --llm --model M --max-llm 3   # + 1 LLM call per question
Label convention (orchestrator, = holdout): VBHN cited as VBHN; appendix/table content -> article = issuing Điều +
"appendix" ("Phụ lục I") + "row" ("STT 4", LLM mode, resolved from the verified quote); docs/attachments without Điều ->
article "" + "section".
Input: jsonl with at least {id, question}.  Output (score.py format + extras):
  {id, answer, cited_refs, retrieved_refs, support_refs, abstain, abstain_reason, s1, context, context_blocks, timings_ms}
  context-only mode: cited_refs = [top-1 retrieved Điều] (extractive placeholder so score.py's abstention metric is
  meaningful) or [] when the deterministic gate abstains; answer = "".
Python: C:\AI\LegalRAG\experiments\C\.venv\Scripts\python.exe (numpy). Set PYTHONDONTWRITEBYTECODE=1.

Design (converged parts credited): C's Điều-level dense index (qwen3-embedding-8b, cut to 1024 dims = Vectorize cap) +
số hiệu regex router (debate 1); F's node tree with deterministic citation labels (appendix/row -> issuing Điều + path)
and F's P5 context policy (doc selection, related-doc pull, short-doc whole read, amendment ops, in-doc BM25 node pick);
G additions: top doc gets top-5 Điều instead of 3 (fixes cx_mh_02 lost by P5 at 1024d; cheaper than a P0 union, see
g6_pipeline_check.json), anchor gate (name+number / OOV
words), province gate (F), hard s1 floor; support_refs (effect Điều) kept OUT of cited_refs.
Vendored copies (frozen): vendor/f_tree.py (F's tree.py), vendor/exp*.py (C's code via F's c_copy).
"""
import os, sys, re, json, time, hashlib, argparse, urllib.request
import numpy as np
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "vendor"))
import exp1_bm25 as E, exp2_hybrid as H, exp3_v2 as X, f_tree as T  # noqa: E402
from exp9_context import XREF, ranked_text  # noqa: E402

P = {"DIMS": 1024, "DELTA": 0.04, "DELTA_REL": 0.12, "MAXDOCS": 4, "SHORT": 12000, "OPSCAP": 4000, "PICK": 2,
     "S1_HARD": 0.45, "S1_LOW": 0.62, "UNION_P0": False, "TOP1": 5}
EFFECT = re.compile(r"hiệu lực|thi hành", re.I)
ISSUE = re.compile(r"kèm theo|Phụ lục|Danh mục|ban hành|Công bố|phê duyệt", re.I)
AMENDING = re.compile(r"sửa đổi|bổ sung|bãi bỏ|thay thế", re.I)
OPS = re.compile(r"^(\d+\.\s*|[a-zđ]\)\s*)?(Sửa đổi|Bổ sung|Thay thế|Bãi bỏ|Thay cụm từ|Điều chỉnh)")
PROVINCES = ["Hà Nội", "Hồ Chí Minh", "TP.HCM", "TP HCM", "Hải Phòng", "Đà Nẵng", "Huế", "Cần Thơ", "Lai Châu", "Điện Biên",
             "Sơn La", "Lạng Sơn", "Quảng Ninh", "Thanh Hóa", "Nghệ An", "Hà Tĩnh", "Cao Bằng", "Tuyên Quang", "Lào Cai",
             "Thái Nguyên", "Phú Thọ", "Bắc Ninh", "Hưng Yên", "Ninh Bình", "Quảng Trị", "Quảng Ngãi", "Gia Lai",
             "Khánh Hòa", "Lâm Đồng", "Đắk Lắk", "Đồng Nai", "Tây Ninh", "Vĩnh Long", "Đồng Tháp", "Cà Mau", "An Giang"]
OLD_TO_NEW = {"TP.HCM": "Hồ Chí Minh", "TP HCM": "Hồ Chí Minh", "Quảng Bình": "Quảng Trị", "Ninh Thuận": "Khánh Hòa", "Thừa Thiên Huế": "Huế", "Bình Định": "Gia Lai",
              "Kon Tum": "Quảng Ngãi", "Đắk Nông": "Lâm Đồng", "Bình Thuận": "Lâm Đồng", "Phú Yên": "Đắk Lắk",
              "Hà Nam": "Ninh Bình", "Nam Định": "Ninh Bình", "Thái Bình": "Hưng Yên", "Hải Dương": "Hải Phòng",
              "Bắc Giang": "Bắc Ninh", "Vĩnh Phúc": "Phú Thọ", "Hòa Bình": "Phú Thọ", "Yên Bái": "Lào Cai",
              "Hà Giang": "Tuyên Quang", "Bắc Kạn": "Thái Nguyên", "Quảng Nam": "Đà Nẵng", "Bình Dương": "Hồ Chí Minh",
              "Bà Rịa - Vũng Tàu": "Hồ Chí Minh", "Long An": "Tây Ninh", "Tiền Giang": "Đồng Tháp", "Bến Tre": "Vĩnh Long",
              "Trà Vinh": "Vĩnh Long", "Sóc Trăng": "Cần Thơ", "Hậu Giang": "Cần Thơ", "Bạc Liêu": "Cà Mau",
              "Kiên Giang": "An Giang", "Bình Phước": "Đồng Nai"}
DOCWORD = re.compile(r"^(Thông tư|Nghị định|Quyết định|Nghị quyết|Luật|Bộ luật|QĐ|NĐ|TT|NQ|Mẫu|Điều|Khoản|Phụ lục|Chỉ thị|Công văn|Kế hoạch|TNDN|Đường bộ)(?=\s)")
STOP_CAP = {"Nhà", "Tôi", "Mình", "Ở", "Theo", "Trong", "Công", "Gia", "Chồng", "Doanh", "Ngân", "Quy", "Hộ", "Nếu", "Đến",
            "Bầu", "Trường", "Hiện", "Ngoài", "Làm", "Bộ"}
NAMENUM = re.compile(r"\b[A-ZĐ][\wÀ-ỹ]*(?:\s+[a-zà-ỹ]+)?\s+\d+\b")  # "Quân y 103"

def fold(s):  # accent-insensitive compare
    import unicodedata
    s = unicodedata.normalize("NFD", T.norm(s).lower().replace("đ", "d"))
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn")

class World:
    def __init__(s):
        t0 = time.perf_counter()
        s.docs, s.idx, s.texts, M = X.build()
        Md = M[:, :P["DIMS"]]; s.M = Md / np.linalg.norm(Md, axis=1, keepdims=True)
        s.dk = {d["key"]: d for d in s.docs}; s.allkeys = set(s.dk)
        s.trees = {d["key"]: T.parse(os.path.join(E.RAW, d["file"])) for d in s.docs}
        s.full = {k: "\n".join(n["text"] for n in t["nodes"]) for k, t in s.trees.items()}
        s.by_unit = defaultdict(list)
        for i, m in enumerate(s.idx.meta): s.by_unit[X.unit(m)].append(i)
        s.chunk_doc = np.array([m["key"] for m in s.idx.meta])
        s.refs = {k: ({E.norm_num(m.group(0)) for m in E.NUM_RE.finditer(t)} & s.allkeys) - {k} for k, t in s.full.items()}
        s.cited_by = defaultdict(set)
        for k, rs in s.refs.items():
            for r in rs: s.cited_by[r].add(k)
        s.nidx = E.BM25(); s.nref = []
        for k, t in s.trees.items():
            for n in t["nodes"]:
                if n["kind"] in ("dieu", "section", "appendix", "prose", "footnote") and n["text"]:
                    s.nidx.add(n["text"][:8000], {"key": k}); s.nref.append(n)
        s.fn = {k: {m.group(1): l for l in t.split("\n") for m in [re.match(r"^\[(\d+)\]", l)] if m} for k, t in s.full.items()}
        # province of a LOCAL doc = province named in its first 3 header lines (issuing body)
        s.prov = {}
        for k, t in s.trees.items():
            head = fold(" ".join(t["nodes"][0]["lines"][:3]))
            if re.search(r"UBND|SGDDT|UY BAN NHAN DAN", fold(s.dk[k]["so_hieu"] + " " + head).upper()):
                s.prov[k] = next((p for p in PROVINCES + list(OLD_TO_NEW) if fold(p) in head), None)
        s.vocab = {w for t in s.full.values() for w in re.findall(r"\w+", t.lower())}
        s.build_s = time.perf_counter() - t0

    def header(s, k, cap=1500): return s.trees[k]["nodes"][0]["text"][:cap]

    def special(s, k):
        main = [n for n in s.trees[k]["nodes"] if n["kind"] == "dieu" and n["sub"] is None]
        eff = next((n for n in reversed(main) if EFFECT.search(n["lines"][0])), None)
        iss = next((n for n in main if ISSUE.search(n["lines"][0])), None)
        return [x for i, x in enumerate((iss, eff)) if x is not None and not (i == 1 and x is iss)]

def ref(W, k, art="", clause="", path=""):
    return {"doc_number": W.dk[k]["so_hieu"], "article": art, "clause": clause, "path": path}

def unit_ref(W, u):  # docs with no Điều in the main body (HD/KH/TB/CĐ...): "Điều N" inside forms is not citable
    return ref(W, u[0], "" if u[1].startswith("#") or not W.trees[u[0]]["main_dieus"] else u[1])

ROWS = {}  # id(ref dict) -> table rows of the tree node behind that block (to resolve "row": "STT n" from a quote)
def node_ref(W, k, n):
    """holdout label convention: appendix/table content -> article = issuing Điều + "appendix" (+ "row" from the quote);
    attachment/prose without Điều (CĐ/CT/TB/NQ phiên họp) -> article "" + "section"."""
    r = ref(W, k, n["article"], path=n["path"]); parts = [x.strip() for x in (n["path"] or "").split("›")]
    if n["kind"] in ("appendix", "section") and parts and parts[0]:
        r["appendix"] = parts[0]
        if len(parts) > 1: r["section"] = " › ".join(parts[1:])
    if n["kind"] == "prose" or not n["article"] or not W.trees[k]["main_dieus"]:
        r["article"] = ""; r["section"] = n["path"] or n["label"]
    if n.get("rows"): ROWS[id(r)] = n["rows"]
    return r

def unit_text(W, u, cbu):
    return ranked_text(W.texts, cbu.get(u, []) + [i for i in W.by_unit[u] if i not in cbu.get(u, [])], 6000)

def xref_units(W, top):
    extra = []
    for u in top[:3]:
        extra += [(u[0], f"Điều {n}") for n in XREF.findall(" ".join(W.texts[i] for i in W.by_unit[u]))]
    if top and not top[0][1].startswith("#"):
        extra += [x for x in W.by_unit if x[0] == top[0][0] and re.search(rf"\b{top[0][1]}\b", " ".join(W.texts[i] for i in W.by_unit[x]))]
    return [x for x in dict.fromkeys(extra) if x in W.by_unit and x not in top][:3]

def gate(W, q, sel, s1):
    """deterministic abstention: (1) s1 floor, (2) province scope (F), (3) entity anchors (G)."""
    fq = fold(q)
    qprov = [p for p in PROVINCES + list(OLD_TO_NEW) if re.search(rf"\b{re.escape(fold(p))}\b", fq)]
    qprov = {OLD_TO_NEW.get(p, p) for p in qprov}
    if s1 < P["S1_HARD"]: return f"s1<{P['S1_HARD']}"
    local = [W.prov.get(k) for k in sel if k in W.prov]
    if qprov and local and len(local) == len(sel) and not any(OLD_TO_NEW.get(p, p) in qprov for p in local if p):
        return f"province {sorted(qprov)} vs selected local docs {local}"
    txt = fold(" ".join(W.full[k] for k in sel))
    an = set()
    for m in NAMENUM.finditer(q):
        a = m.group(0).strip()
        if a.split()[0] in STOP_CAP: a = " ".join(a.split()[1:])
        if len(a.split()) >= 2 and a[0].isupper() and not DOCWORD.match(a) and not re.search(r"năm \d{4}$", a): an.add(a)
    an |= {w for w in re.findall(r"\w+", q) if re.fullmatch(r"[a-z]{4,}", w) and w not in W.vocab}
    miss = sorted(a for a in an if fold(a) not in txt)
    # anchors only decide in F's "low" zone (s1 < 0.62, F's dev threshold): a missing loanword at high s1 is not enough
    return f"anchor not in selected docs: {miss} (s1={s1:.3f})" if miss and s1 < P["S1_LOW"] else ""

def contexts(W, q, qv):
    """-> blocks [(ref, text)], ranked units, s1, sel docs.  Mirrors F's P5 (exp_f2_context.contexts) + P0 union."""
    units, cbu = X.retrieve(q, qv, W.idx, W.M, "denseR", W.allkeys)
    sims = W.M @ qv
    found = {E.norm_num(m.group(0)) for m in E.NUM_RE.finditer(q)} & W.allkeys
    docbest = {}
    for i in np.argsort(-sims)[:400]:
        k = W.chunk_doc[i]
        if found and k not in found: continue
        docbest.setdefault(k, float(sims[i]))
    rd = sorted(docbest, key=lambda k: -docbest[k]); s1 = docbest[rd[0]]
    sel = [k for k in rd[:3] if docbest[k] >= s1 - P["DELTA"]] or rd[:1]
    sel2 = list(sel)
    for k in sel:
        for r in sorted(W.refs[k] | W.cited_by[k]):
            if r not in sel2 and r in docbest and docbest[r] >= s1 - P["DELTA_REL"]: sel2.append(r)
    sel2 = sel2[:P["MAXDOCS"]]
    blocks, seen_units = [], set()
    def add_units(us):
        for u in us:
            if u in seen_units: continue
            seen_units.add(u); blocks.append((unit_ref(W, u), unit_text(W, u, cbu)))
    for j, k in enumerate(sel2):
        if len(W.full[k]) <= P["SHORT"]:
            blocks.append((ref(W, k, path="toàn văn"), W.full[k])); continue
        du = [u for u in units if u[0] == k][: (P["TOP1"] if j == 0 else 2)]
        blocks.append((ref(W, k, path="phần đầu"), W.header(k)))
        for n in W.special(k): blocks.append((node_ref(W, k, n), n["text"][:2500]))
        add_units(du + xref_units(W, du))
        b = "\n".join(t for _, t in blocks)
        fns = [W.fn[k][x] for x in sorted(set(re.findall(r"\[(\d+)\]", b))) if x in W.fn[k]]
        if fns: blocks.append((ref(W, k, path="chú thích VBHN"), "\n".join(fns)))
    for k in sel2:  # amendment operations (P4)
        ty = " ".join(l for l in W.trees[k]["nodes"][0]["lines"][:15] if l.isupper() and len(l) > 8)
        if AMENDING.search(ty):
            ls = [(n, l) for n in W.trees[k]["nodes"] if n["kind"] == "dieu" and n["sub"] is None for l in n["lines"] if OPS.match(l)]
            if ls: blocks.append((ref(W, k, path="thao tác sửa đổi"), "\n".join(f"[{n['article']}] {l}" for n, l in ls)[:P["OPSCAP"]]))
    for k in sel2:  # in-doc BM25 node pick (P5)
        if len(W.full[k]) <= P["SHORT"]: continue
        for i, _ in W.nidx.search(q, P["PICK"], {k}):
            n = W.nref[i]; blocks.append((node_ref(W, k, n), n["text"][:2500]))
    if P["UNION_P0"]:  # G: never drop what the debate-1 default (top-5 [+ xref]) had
        add_units(units[:5] + (xref_units(W, units[:5]) if P["UNION_P0"] == "xref" else []))
    return blocks, units, s1, sel2

def support_refs(W, sel):
    return [ref(W, k, n["article"], path="hiệu lực") for k in sel for n in W.special(k)[-1:] if EFFECT.search(n["lines"][0])]

# ---------------- embeddings + optional LLM ----------------
def embed_questions(qs, qcache=None):
    """qcache: optional .npz path (sha1(question) -> vector). None = no file read/write (blind runs leak nothing)."""
    cache = dict(np.load(qcache)) if qcache and os.path.exists(qcache) else {}
    key = lambda q: hashlib.sha1(q.encode("utf-8")).hexdigest()
    todo = [q for q in dict.fromkeys(x["question"] for x in qs) if key(q) not in cache]
    for i in range(0, len(todo), 32):
        V = H.embed(todo[i:i + 32]); cache.update({key(q): v for q, v in zip(todo[i:i + 32], V)})
    if todo and qcache: np.savez(qcache, **cache)
    out = {}
    for x in qs:
        v = cache[key(x["question"])][:P["DIMS"]]; out[x["id"]] = v / np.linalg.norm(v)
    return out

PROMPT = """Bạn là trợ lý pháp lý. CHỈ dùng các khối ngữ cảnh dưới đây (mỗi khối có mã [B#] và nhãn văn bản).
Trả về DUY NHẤT JSON: {"answer": "...", "claims": [{"block": "B#", "clause": "Khoản N hoặc rỗng", "quote": "trích NGUYÊN VĂN ngắn từ khối"}], "insufficient": false}
Mọi ý trong answer phải có claim. Nếu ngữ cảnh không đủ (khác địa phương/đối tượng, không có số liệu) thì insufficient=true, claims=[].
"""

def llm_answer(model, q, blocks):
    ctx = "\n\n".join(f"[B{i}] {r['doc_number']} | {r['article']} {('› ' + r['path']) if r['path'] else ''}\n{t}" for i, (r, t) in enumerate(blocks))
    body = {"model": model, "messages": [{"role": "user", "content": PROMPT + "\nCÂU HỎI: " + q + "\n\n" + ctx}], "temperature": 0, "max_tokens": 4000}
    t0 = time.perf_counter(); r = H.post("chat/completions", body); dt = time.perf_counter() - t0
    if "choices" not in r: raise RuntimeError(str(r)[:300])
    txt = r["choices"][0]["message"]["content"] or ""
    try: js = json.loads(txt[txt.index("{"): txt.rindex("}") + 1])
    except Exception: js = {"answer": txt, "claims": [], "insufficient": False}
    return js, dt, r.get("usage", {})

def verify(js, blocks):
    """quote must be a substring (flat-normalised) of the block it cites; label comes from the block, not the LLM."""
    cites, bad = [], 0
    for c in js.get("claims") or []:
        m = re.match(r"B?(\d+)", str(c.get("block", "")))
        if not m or int(m.group(1)) >= len(blocks): bad += 1; continue
        r, t = blocks[int(m.group(1))]
        fq = T.flat(c.get("quote", ""))
        if fq and fq in T.flat(t):
            cr = {k2: v for k2, v in r.items() if k2 in ("doc_number", "article", "path", "appendix", "section")}
            cr["clause"] = c.get("clause", "") or ""
            row = next((x for x in ROWS.get(id(r), []) if x["stt"] and fq in T.flat(x["text"])), None)
            if row: cr["row"] = f"STT {row['stt']}"
            cites.append(cr)
        else: bad += 1
    return [dict(x) for x in {json.dumps(c, sort_keys=True, ensure_ascii=False): c for c in cites}.values()], bad

def run(qs, use_llm=False, model=None, max_llm=0, W=None, qcache=None):
    W = W or World(); Q = embed_questions(qs, qcache); out = []; n_llm = 0
    for x in qs:
        t0 = time.perf_counter(); blocks, units, s1, sel = contexts(W, x["question"], Q[x["id"]]); t_ctx = time.perf_counter() - t0
        reason = gate(W, x["question"], sel, s1)
        retrieved = list({json.dumps(r, sort_keys=True, ensure_ascii=False): r for r in
                          [unit_ref(W, u) for u in units[:10]] + [r for r, _ in blocks]}.values())
        rec = {"id": x["id"], "answer": "", "cited_refs": [] if reason else [unit_ref(W, units[0])], "retrieved_refs": retrieved,
               "support_refs": support_refs(W, sel), "abstain": bool(reason), "abstain_reason": reason, "s1": round(s1, 4),
               "context_blocks": [r for r, _ in blocks], "context": "\n\n".join(t for _, t in blocks),
               "timings_ms": {"context": round(t_ctx * 1000, 1)}, "mode": "context-only"}
        if use_llm and not reason and n_llm < max_llm:
            try:
                js, dt, usage = llm_answer(model, x["question"], blocks); n_llm += 1
                cites, bad = verify(js, blocks)
                rec.update({"mode": "llm", "answer": js.get("answer", ""), "cited_refs": cites, "bad_claims": bad, "usage": usage})
                rec["timings_ms"]["llm"] = round(dt * 1000)
                if js.get("insufficient") or not cites:
                    rec.update({"abstain": True, "abstain_reason": "llm insufficient / no verified quote", "cited_refs": []})
            except Exception as e:  # 429 / quota: keep context-only record, stop calling
                rec["llm_error"] = str(e)[:200]; max_llm = n_llm
        out.append(rec)
    return out, W

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--in", dest="inp", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--llm", action="store_true"); ap.add_argument("--model", default="nvidia/nemotron-3-ultra-550b-a55b:free")
    ap.add_argument("--qcache", default=None, help="optional .npz cache of question embeddings (default: none)")
    ap.add_argument("--max-llm", type=int, default=3); ap.add_argument("--no-context", action="store_true", help="drop context text from output")
    a = ap.parse_args()
    qs = [{"id": j["id"], "question": j["question"]} for j in (json.loads(l) for l in open(a.inp, encoding="utf-8") if l.strip())]
    res, W = run(qs, a.llm, a.model, a.max_llm, qcache=a.qcache)
    with open(a.out, "w", encoding="utf-8") as f:
        for r in res:
            if a.no_context: r.pop("context")
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(json.dumps({"n": len(res), "abstained": sum(r["abstain"] for r in res), "world_build_s": round(W.build_s, 2),
                      "ctx_ms_p50": float(np.median([r["timings_ms"]["context"] for r in res])),
                      "ctx_tok_mean_est": int(np.mean([len(r.get("context", "")) for r in res]) / 3) if not a.no_context else None,
                      "embed_cost_usd": H.COST["embed"]}, ensure_ascii=False))

if __name__ == "__main__":
    main()
