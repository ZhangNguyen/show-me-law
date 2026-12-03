r"""H: three retrieval methods (M1 P5-dense, M2 hybrid multi-scale, M3 LLM router 2-stage) on one World.
Embedding = qwen3-embedding:0.6b via local Ollama (Workers AI has the same model); corpus vectors reuse G's cache.
LLM = gpt-6-luna via codex (llm.py). 0 OpenRouter calls.
Run:  set PYTHONDONTWRITEBYTECODE=1 & C:\LegalRAG\experiments\C\.venv\Scripts\python.exe h_core.py --method M1 --set dev --tag r0
"""
import os, sys, re, json, time, hashlib, argparse, urllib.request
import numpy as np
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "vendor")); sys.path.insert(0, HERE)
import g_pipeline as GP  # noqa: E402  (copy of experiments/G/pipeline_final.py, paths repointed)
import llm  # noqa: E402
E, X, T = GP.E, GP.X, GP.T

EVAL = r"C:\LegalRAG\data\eval"
SETS = {"dev": ["legal_benchmark_v2.jsonl", "legal_benchmark_complex.jsonl"], "holdout": ["holdout_blind.jsonl"], "holdout2": ["holdout2_blind.jsonl"], "dev4": ["legal_benchmark_v2.jsonl", "legal_benchmark_complex.jsonl", "holdout_blind.jsonl", "holdout2_blind.jsonl"], "holdout3": ["holdout3_blind.jsonl"]}
EMB06 = r"C:\LegalRAG\experiments\G\emb_qwen3-embedding_0.6b.npy"
QCACHE = os.path.join(HERE, "qemb_06b.npz")
OUT = os.path.join(HERE, "runs"); os.makedirs(OUT, exist_ok=True)

# round-0 parameters (pre-registered in 06 §1); rounds override via --cfg JSON.
# Orchestrator update: main embedding = qwen3-embedding-8b@1024 (gate thresholds = G's 0.45/0.62);
# the 0.6b runs (tag r0/r1a.. with {"EMB":"06b","S1_HARD":0.40,"S1_LOW":0.57}) are the edge/Workers-AI control.
CFG = {"EMB": "8b", "S1_HARD": 0.45, "S1_LOW": 0.62, "TOP1": 5, "TOPN": 2, "NDOC": 3, "CANDS": 12, "PICK_SL": 3, "ROUTER_MAX": 3,
       "GEN_EFFORT": "low", "UNIT_CAP": 6000, "SHORT": 12000, "SHORT2": 12000, "HEADER_CAP": 1500, "SPECIAL_CAP": 2500,
       "SLICE_CAP": 2500, "SL_NB": 1, "PROMPT": "v1", "CLAUSE_FROM_QUOTE": False, "SLICE_ALL": False}

def load_set(name):
    return [json.loads(l) for f in SETS[name] for l in open(os.path.join(EVAL, f), encoding="utf-8") if l.strip()]

# ---------------- embeddings (Ollama local; cached by sha1) ----------------
QCACHE8 = os.path.join(HERE, "qemb_8b.npz")   # starts as a copy of G/pipeline_qemb_cache.npz (v2+complex)
EMB_LOG = os.path.join(OUT, "embed_8b_log.jsonl")

def qembed8b(qs):
    """qwen3-embedding-8b via OpenRouter (orchestrator exception: query embedding only, total <= 0.02 USD).
    One question per request so the logged latency is a real single-query latency. Cut to 1024 dims (Vectorize cap)."""
    cache = dict(np.load(QCACHE8)) if os.path.exists(QCACHE8) else {}
    key = lambda q: hashlib.sha1(q.encode("utf-8")).hexdigest()
    todo = [q for q in dict.fromkeys(qs) if key(q) not in cache]
    lat = []
    for q in todo:
        c0 = GP.H.COST["embed"]; t0 = time.perf_counter(); v = GP.H.embed([q])[0]; dt = time.perf_counter() - t0
        cache[key(q)] = v; lat.append(dt)
        with open(EMB_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps({"sha1": key(q), "sec": round(dt, 3), "usd": GP.H.COST["embed"] - c0}) + "\n")
        np.savez(QCACHE8, **cache)
        assert GP.H.COST["embed"] < 0.02, "embedding budget"
    out = {}
    for q in qs:
        v = cache[key(q)][:1024]; out[q] = v / np.linalg.norm(v)
    return out, lat

def qembed(qs):
    if CFG["EMB"] == "8b": return qembed8b(qs)
    cache = dict(np.load(QCACHE)) if os.path.exists(QCACHE) else {}
    key = lambda q: hashlib.sha1(q.encode("utf-8")).hexdigest()
    todo = [q for q in dict.fromkeys(qs) if key(q) not in cache]
    lat = []
    for q in todo:
        t0 = time.perf_counter()
        body = json.dumps({"model": "qwen3-embedding:0.6b", "input": [q], "truncate": True}).encode()
        r = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11434/api/embed", body,
                                                                    {"Content-Type": "application/json"}), timeout=120))
        cache[key(q)] = np.array(r["embeddings"][0], dtype=np.float32); lat.append(time.perf_counter() - t0)
    if todo: np.savez(QCACHE, **cache)
    out = {}
    for q in qs:
        v = cache[key(q)]; out[q] = v / np.linalg.norm(v)
    return out, lat

# ---------------- world ----------------
KHOAN = re.compile(r"^(\d+)\.\s")

def make_slices(n):
    """slice = one Khoản-ish block (<=1200 chars) or one table row (+ table header). First line of node = title."""
    out, cur = [], []
    def flush():
        if cur: out.append("\n".join(cur))
    for l in n["lines"][1:] or n["lines"]:
        if l.startswith("‖"):
            flush(); cur = []
            row = next((r for r in n["rows"] if r["text"] == l), None)
            hdr = row["header"] if row and row["header"] and row["header"] != l else ""
            out.append((hdr + "\n" if hdr else "") + l); continue
        if cur and (KHOAN.match(l) or sum(map(len, cur)) > 1200):
            flush(); cur = []
        cur.append(l)
    flush()
    return out

class HWorld(GP.World):
    def __init__(s):
        super().__init__()  # GP.World already sets s.M = qwen3-8b corpus cache cut to 1024 dims, normalised
        if CFG["EMB"] == "06b":
            M = np.load(EMB06); assert len(M) == len(s.texts)
            s.M = M / np.linalg.norm(M, axis=1, keepdims=True)
        t0 = time.perf_counter()
        s.sidx = E.BM25(); s.slices = []; s.node_slices = {}
        for k, t in s.trees.items():
            for n in t["nodes"]:
                if n["kind"] in ("preamble", "tail", "subsec") or not n["text"]: continue
                sl = make_slices(n); s.node_slices[id(n)] = sl
                for j, txt in enumerate(sl):
                    s.sidx.add(n["lines"][0][:200] + "\n" + txt, {"key": k}); s.slices.append((k, n, j))
        s.slice_build_s = time.perf_counter() - t0

# ---------------- retrieval ----------------
def rank(W, q, qv, hybrid, allow=None):
    sims = W.M @ qv
    if allow: sims = np.where(np.isin(W.chunk_doc, list(allow)), sims, -1.0)
    dn = [int(i) for i in np.argsort(-sims)[:100]]
    docbest = {}
    for i in np.argsort(-sims)[:400]:
        if sims[i] <= -1: break
        docbest.setdefault(W.chunk_doc[i], float(sims[i]))
    bm_docrank = {}
    if hybrid:
        bm = [i for i, _ in W.idx.search(q, 100, allow)]
        f = defaultdict(float)
        for lst in (bm, dn):
            for r, i in enumerate(lst): f[i] += 1 / (60 + r)
        # round 2 (M2, from dev errors nodoc_004/025/035): BM25 in the Điều ranking pulled wrong Điều; keep it for doc fusion only
        ranked = dn if CFG.get("UNITS") == "dense" else sorted(f, key=lambda i: -f[i])
        for i in bm: bm_docrank.setdefault(W.chunk_doc[i], len(bm_docrank))
        dd = {k: r for r, k in enumerate(sorted(docbest, key=lambda k: -docbest[k]))}
        fd = defaultdict(float)
        for d in (dd, bm_docrank):
            for k, r in d.items(): fd[k] += 1 / (60 + r)
        docorder = sorted(fd, key=lambda k: -fd[k])
    else:
        ranked = dn; docorder = sorted(docbest, key=lambda k: -docbest[k])
    units, cbu = [], {}
    for i in ranked:
        u = X.unit(W.idx.meta[i])
        if u not in cbu: units.append(u); cbu[u] = []
        cbu[u].append(i)
    s1 = max(docbest.values()) if docbest else 0.0
    return units, cbu, docbest, docorder, bm_docrank, s1

def found_docs(W, q):
    return {E.norm_num(m.group(0)) for m in E.NUM_RE.finditer(q)} & W.allkeys

def select_docs(W, method, docbest, docorder, bm_docrank, s1):
    if method == "M1":
        sel = [k for k in docorder[:3] if docbest[k] >= s1 - GP.P["DELTA"]] or docorder[:1]
    else:  # M2: fused top doc + next fused docs that are close in dense OR top-2 in BM25
        sel = docorder[:1] + [k for k in docorder[1:CFG["NDOC"]] if docbest.get(k, 0) >= s1 - GP.P["DELTA"] or bm_docrank.get(k, 99) < 2]
    sel2 = list(sel)
    for k in sel:
        for r in sorted(W.refs[k] | W.cited_by[k]):
            if r not in sel2 and r in docbest and docbest[r] >= s1 - CFG.get("DELTA_REL", GP.P["DELTA_REL"]): sel2.append(r)
    return sel2[:CFG.get("MAXDOCS", GP.P["MAXDOCS"])]

def slice_pick(W, q, k, n_pick):
    out = []
    for i, _ in W.sidx.search(q, n_pick, {k}):
        _, n, j = W.slices[i]; sl = W.node_slices[id(n)]
        txt = "\n".join([n["lines"][0][:300]] + sl[max(0, j - CFG["SL_NB"]): j + 1 + CFG["SL_NB"]])[:CFG["SLICE_CAP"]]
        out.append((GP.node_ref(W, k, n), txt))
    return out

# ---------------- M4 (debate 4): structural context expansion, all behind flags (default off = M2-A-final) ----------------
# 1. XREF2: internal references incl. "Điều N <loại văn bản> này" / "của Luật này" (old XREF dropped them as external)
DOCTYPE = r"(?:Luật|Nghị định|Thông tư|Quyết định|Nghị quyết|Bộ luật|Pháp lệnh|Quy chế|Quy định|Chỉ thị)"
INT_REF = re.compile(rf"\bĐiều\s+(\d+[a-zđ]?)\b(?=\s*(?:của\s+)?{DOCTYPE}\s+này|(?!\s*(?:của\s+)?{DOCTYPE}))")
EFFECT_HL = re.compile(r"hiệu lực", re.I); TRANS = re.compile(r"chuyển tiếp", re.I)

def special2(W, k):
    """EFFECT2: effect Điều = last main Điều whose title says 'hiệu lực' (old rule took the last 'thi hành' = the
    'trách nhiệm thi hành' Điều in QĐ/NQ), + transition Điều ('chuyển tiếp')."""
    main = [n for n in W.trees[k]["nodes"] if n["kind"] == "dieu" and n["sub"] is None]
    iss = next((n for n in main if GP.ISSUE.search(n["lines"][0])), None)
    eff = next((n for n in reversed(main) if EFFECT_HL.search(n["lines"][0])), None) or \
          next((n for n in reversed(main) if GP.EFFECT.search(n["lines"][0])), None)
    tr = next((n for n in main if TRANS.search(n["lines"][0])), None)
    out = []
    for n in (iss, eff, tr):
        if n is not None and all(n is not m for m in out): out.append(n)
    return out

def _overlap(q, text):
    qt = set(E.toks(q)); return len(qt & set(E.toks(text[:3000])))

def expansions(W, q, blocks, sel2):
    """-> [(priority, block)] one structural step from what is already in context (no recursion)."""
    ctx = T.flat("\n".join(t for _, t in blocks)); out = []
    whole = {E.norm_num(r["doc_number"]) for r, t in blocks if r.get("path") == "toàn văn"}
    for k in sel2:
        if k in whole: continue
        raw = "\n".join(t for r, t in blocks if E.norm_num(r["doc_number"]) == k)
        if CFG.get("XREF2"):
            cap = CFG.get("XREF_CAP", 2000); picked = []
            for num in dict.fromkeys(INT_REF.findall(raw)):
                cands = [n for n in W.trees[k]["nodes"] if n["kind"] == "dieu" and n["article"] == f"Điều {num}"]
                # XREF_FULL: a node only counts as present if its first `cap` chars are all in context (SPECIAL/units may be truncated)
                cands = [n for n in cands if (T.flat(n["text"][:cap]) if CFG.get("XREF_FULL") else H_flat_head(n)) not in ctx]
                if cands: picked.append(max(cands, key=lambda n: _overlap(q, n["text"])))
            if CFG.get("XREF_RANK"): picked.sort(key=lambda n: -_overlap(q, n["text"]))  # most question-related referenced Điều first
            for n in picked[:CFG.get("XREF_MAX", 3)]:
                out.append((1, (GP.node_ref(W, k, n), n["text"][:cap])))
        if CFG.get("APPX"):  # appendix/list rows of a selected doc that the issuing Điều calls ("ban hành kèm theo")
            hits = [i for i, _ in W.sidx.search(q, 40, {k}) if W.slices[i][1]["kind"] in ("appendix", "section")][:CFG.get("APPX_PICK", 3)]
            for i in hits:
                _, n, j = W.slices[i]; sl = W.node_slices[id(n)]
                txt = "\n".join([n["lines"][0][:300]] + sl[j:j + 1])[:CFG["SLICE_CAP"]]
                if T.flat(sl[j])[:200] not in ctx: out.append((2, (GP.node_ref(W, k, n), txt)))
    return out

def H_flat_head(n): return nflat(n)[:200]

def apply_budget(blocks, exp):
    """add expansion blocks by priority while the ADDED chars stay within EXP_BUDGET (chars)."""
    used, budget = 0, CFG.get("EXP_BUDGET", 6000)
    for _, b in sorted(exp, key=lambda x: x[0]):
        if used + len(b[1]) > budget: continue
        blocks.append(b); used += len(b[1])
    return blocks

def assemble(W, q, units, cbu, sel2, use_slices, s1=1.0):
    blocks, seen = [], set()
    if CFG.get("WHOLE_LOW") and s1 < CFG.get("WHOLE_S1", 0.57) and sel2 and len(W.full[sel2[0]]) <= CFG.get("WHOLE_MAX", 30000):
        blocks.append((GP.ref(W, sel2[0], path="toàn văn"), W.full[sel2[0]]))  # 3. low confidence: read top doc whole
    multi = len(sel2) >= 2
    def add_units(us):
        for u in us:
            if u in seen: continue
            seen.add(u); blocks.append((GP.unit_ref(W, u), GP.ranked_text(W.texts, cbu.get(u, []) + [i for i in W.by_unit[u] if i not in cbu.get(u, [])], CFG["UNIT_CAP"])))
    for j, k in enumerate(sel2):
        if any(r.get("path") == "toàn văn" and E.norm_num(r["doc_number"]) == k for r, _ in blocks): continue
        if len(W.full[k]) <= (CFG["SHORT"] if j == 0 else CFG["SHORT2"]):
            blocks.append((GP.ref(W, k, path="toàn văn"), W.full[k])); continue
        du = [u for u in units if u[0] == k][: (CFG["TOP1"] if j == 0 else (CFG.get("TOPN_MULTI") or CFG["TOPN"]) if multi else CFG["TOPN"])]
        blocks.append((GP.ref(W, k, path="phần đầu"), W.header(k, CFG["HEADER_CAP"])))
        for n in (special2(W, k) if CFG.get("EFFECT2") else W.special(k)): blocks.append((GP.node_ref(W, k, n), n["text"][:CFG["SPECIAL_CAP"]]))
        add_units(du + GP.xref_units(W, du))
        b = "\n".join(t for _, t in blocks)
        fns = [W.fn[k][x] for x in sorted(set(re.findall(r"\[(\d+)\]", b))) if x in W.fn[k]]
        if fns: blocks.append((GP.ref(W, k, path="chú thích VBHN"), "\n".join(fns)))
    for k in sel2:  # amendment operations
        ty = " ".join(l for l in W.trees[k]["nodes"][0]["lines"][:15] if l.isupper() and len(l) > 8)
        if GP.AMENDING.search(ty):
            ls = [(n, l) for n in W.trees[k]["nodes"] if n["kind"] == "dieu" and n["sub"] is None for l in n["lines"] if GP.OPS.match(l)]
            if ls: blocks.append((GP.ref(W, k, path="thao tác sửa đổi"), "\n".join(f"[{n['article']}] {l}" for n, l in ls)[:GP.P["OPSCAP"]]))
    for k in sel2:  # in-doc fine-grained pick
        if any(r.get("path") == "toàn văn" and E.norm_num(r["doc_number"]) == k for r, _ in blocks) and not CFG["SLICE_ALL"]: continue
        if use_slices: blocks += slice_pick(W, q, k, CFG["PICK_SL"])
        else:
            for i, _ in W.nidx.search(q, GP.P["PICK"], {k}):
                n = W.nref[i]; blocks.append((GP.node_ref(W, k, n), n["text"][:2500]))
    if CFG.get("XREF2") or CFG.get("APPX"): blocks = apply_budget(blocks, expansions(W, q, blocks, sel2))
    return blocks

ROUTER = """Bạn là bộ định tuyến cho hệ hỏi đáp văn bản pháp luật Việt Nam. Dưới đây là CÂU HỎI và danh sách văn bản ứng viên [D#]
(số hiệu, tên, đoạn trích khớp nhất). Chọn tối đa {m} văn bản CẦN ĐỌC để trả lời (xếp theo mức liên quan, văn bản chính trước).
Nếu không văn bản nào có thể chứa câu trả lời (sai địa phương, sai đối tượng, nội dung không có) thì trả docs rỗng.
Không dùng công cụ. Trả về DUY NHẤT JSON: {{"docs": ["D#", ...]}}
"""

def card(W, k, units, cbu):
    head = W.dk[k]["head"][:220]
    agency = W.trees[k]["nodes"][0]["lines"][0][:80]
    snips = [W.texts[cbu[u][0]].split("\n", 1)[-1][:200].replace("\n", " ") for u in units if u[0] == k][:2]
    return f"{head} | cơ quan: {agency}\n" + "\n".join("   - " + s for s in snips)

def contexts(W, method, q, qv):
    """-> dict(blocks, units, s1, sel, router_prompt, router_out, t_det)"""
    t0 = time.perf_counter(); found = found_docs(W, q); rp = None
    hybrid = method in ("M2", "M3")
    units, cbu, docbest, docorder, bmr, s1 = rank(W, q, qv, hybrid, found or None)
    if method == "M3":
        if found: sel = sorted(found, key=lambda k: -docbest.get(k, 0))[:CFG["ROUTER_MAX"]]
        else:
            cands = docorder[:CFG["CANDS"]]
            rp = ROUTER.format(m=CFG["ROUTER_MAX"]) + "\nCÂU HỎI: " + q + "\n\n" + "\n".join(f"[D{i}] " + card(W, k, units, cbu) for i, k in enumerate(cands))
            sel = None  # filled by router
        t_det = time.perf_counter() - t0
        return {"units": units, "cbu": cbu, "s1": s1, "sel": sel, "cands": None if found else cands, "router_prompt": rp, "t_det": t_det}
    sel2 = select_docs(W, method, docbest, docorder, bmr, s1)
    blocks = assemble(W, q, units, cbu, sel2, use_slices=(method == "M2"), s1=s1)
    if method == "M2" and CFG.get("SUBQ"): subq_expand(W, q, found, sel2, blocks)
    return {"units": units, "cbu": cbu, "s1": s1, "sel": sel2, "blocks": blocks, "t_det": time.perf_counter() - t0}

def subq_expand(W, q, found, sel2, blocks):
    """SUBQ, ported unchanged from bên B (experiments/H2/h_core.py, debate 4 round 1): retrieval per question PART.
    Each part of a multi-part question (subquestions() >= 2) gets its own hybrid ranking: (a) its top doc joins if not
    selected (<= SUBQ_MAXDOCS docs, score >= part's s1 - DELTA), (b) its top-2 Điều in selected docs not yet in context.
    Extra text <= SUBQ_CAP chars (B's pre-set 9000, not swept)."""
    sq = subquestions(q)
    if len(sq) < 2: return
    V, _ = qembed(sq); budget = CFG.get("SUBQ_CAP", 9000); used = 0
    have = {(E.norm_num(r["doc_number"]), r.get("article", "")) for r, _ in blocks}
    full = {E.norm_num(r["doc_number"]) for r, _ in blocks if r.get("path") == "toàn văn"}
    def add(ref, txt):
        nonlocal used
        if used + len(txt) > budget: return False
        blocks.append((ref, txt)); used += len(txt); return True
    for s in sq:
        u2, cbu2, db2, do2, _, s1b = rank(W, s, V[s], True, found or None)
        top = do2[0] if do2 else None
        if top and top not in sel2 and len(sel2) < CFG.get("SUBQ_MAXDOCS", 5) and db2.get(top, 0) >= s1b - GP.P["DELTA"]:
            sel2.append(top)
            if len(W.full[top]) <= CFG["SHORT2"]:
                if add(GP.ref(W, top, path="toàn văn"), W.full[top]): full.add(top)
            else: add(GP.ref(W, top, path="phần đầu"), W.header(top, CFG["HEADER_CAP"]))
        for u in [u for u in u2 if u[0] in sel2 and u[0] not in full][:2]:
            r = GP.unit_ref(W, u)
            if (u[0], r["article"]) in have: continue
            if add(r, GP.ranked_text(W.texts, cbu2.get(u, []) + [i for i in W.by_unit[u] if i not in cbu2.get(u, [])], CFG["UNIT_CAP"])):
                have.add((u[0], r["article"]))

def m3_after_router(W, q, qv, c, chosen):
    t0 = time.perf_counter()
    sel = chosen
    if sel:
        units, cbu, *_ = rank(W, q, qv, False, set(sel))
        c["units"], c["cbu"] = units, cbu
        c["blocks"] = assemble(W, q, units, cbu, sel, use_slices=False)
    else: c["blocks"] = []
    c["sel"] = sel; c["t_det"] += time.perf_counter() - t0
    return c

# ---------------- generation + verification ----------------
# debate 3 / A round 1: v2 = compact output (I2: answer <= 60 words, quotes 5-25 words) + citation coverage (I3: from dev
# multi_doc/validity errors where the 2nd document / effect Điều was used in the answer but never claimed)
PROMPT_V2 = """Bạn là trợ lý pháp lý. CHỈ dùng các khối ngữ cảnh dưới đây (mỗi khối có mã [B#] và nhãn văn bản).
Trả về DUY NHẤT JSON: {"answer": "...", "claims": [{"block": "B#", "quote": "..."}], "insufficient": false}
- answer: ngắn gọn, tối đa 60 từ, đi thẳng vào ý được hỏi.
- claims: mỗi văn bản, mỗi Điều/Khoản mà answer dựa vào phải có ít nhất 1 claim riêng (kể cả Điều quy định hiệu lực/thời điểm áp dụng nếu answer nói về hiệu lực). quote = 5–25 từ chép NGUYÊN VĂN liên tục từ khối đó, không thêm "...".
- Nếu ngữ cảnh không đủ (khác địa phương/đối tượng, không có số liệu) thì insufficient=true, claims=[].
"""

# v3 = I2 only (compact output, no coverage instruction) -- ablation after v2 lowered A on dev
PROMPT_V3 = """Bạn là trợ lý pháp lý. CHỈ dùng các khối ngữ cảnh dưới đây (mỗi khối có mã [B#] và nhãn văn bản).
Trả về DUY NHẤT JSON: {"answer": "...", "claims": [{"block": "B#", "quote": "..."}], "insufficient": false}
- answer: ngắn gọn, tối đa 60 từ, đi thẳng vào ý được hỏi.
- claims: mọi ý trong answer phải có claim. quote = 5–25 từ chép NGUYÊN VĂN liên tục từ khối đó, không thêm "...".
- Nếu ngữ cảnh không đủ (khác địa phương/đối tượng, không có số liệu) thì insufficient=true, claims=[].
"""

# C1 "checklist vế câu hỏi" ported from bên B (experiments/H2/h_core.py, debate 3 round 2), unchanged except: with PROMPT v2
# (I2: answer <= 60 words) the word limit is stated per part, as B suggested ("<= 60 từ mỗi vế").
ASK = re.compile(r"\b(bao lâu|bao nhiêu|mấy|ai|khi nào|lúc nào|nào|gì|ở đâu|thế nào|ra sao|có phải|hay không|được không)\b|(?:không|chưa)\s*$", re.I)

def subquestions(q):
    """deterministic split of a multi-part question into its asked parts (no LLM); question-less clauses are context."""
    out, ctx = [], ""
    for seg in re.split(r"\?|;|,|\s+và\s+|:", q):
        seg = seg.strip(" .")
        if not seg: continue
        if ASK.search(seg): out.append((ctx + " " + seg).strip() if ctx and not out else seg); ctx = ""
        else: ctx = (ctx + " " + seg).strip()
    return out

def gen_prompt(q, blocks):
    ctx = "\n\n".join(f"[B{i}] {r['doc_number']} | {r['article']} {('› ' + r['path']) if r.get('path') else ''}\n{t}" for i, (r, t) in enumerate(blocks))
    pr = {"v2": PROMPT_V2, "v3": PROMPT_V3}.get(CFG.get("PROMPT"), GP.PROMPT)
    chk = ""
    if CFG.get("CHECKLIST"):  # single-part questions keep the exact prompt without C1
        sq = subquestions(q)
        if len(sq) >= 2:
            chk = (f"Câu hỏi có {len(sq)} vế. answer phải trả lời ĐỦ từng vế theo thứ tự (1), (2)...; vế nào ngữ cảnh không có thì nói rõ vế đó."
                   " Mỗi vế có ít nhất 1 claim." + (" Giới hạn 60 từ tính cho MỖI vế." if CFG.get("PROMPT") == "v2" else "") + "\n"
                   + "\n".join(f"({i + 1}) {s}" for i, s in enumerate(sq)) + "\n")
    return pr + "Không dùng công cụ.\nCÂU HỎI: " + q + "\n" + chk + "\n" + ctx + "\n" * CFG.get("NONCE", 0)  # NONCE>0 = resample (as in H2)

def clause_of(text, quote):
    """Khoản = last 'N. ' line at or before the line holding the quote (deterministic, F's idea)."""
    fq = T.flat(quote); last = ""
    for l in text.split("\n"):
        m = KHOAN.match(l)
        if m: last = f"Khoản {m.group(1)}"
        if fq[:60] and fq[:60] in T.flat(l): return last
    return ""

ELLIPSIS = re.compile(r"\s*(?:\.\.\.|…)\s*")
_FLAT = {}
def nflat(n):
    if id(n) not in _FLAT: _FLAT[id(n)] = T.flat(n["text"])
    return _FLAT[id(n)]

ELLIPSIS2 = re.compile(r"\s*(?:\[\s*(?:\.\.\.|…)\s*\]|\.\.\.|…|;\s+)\s*")  # round 2: '[...]' and list items joined by '; '
def quote_segs(q):
    if CFG.get("QUOTE") != "v2": return [s for s in (T.flat(p) for p in ELLIPSIS.split(q or "")) if len(s) >= 8]
    return [s for s in (T.flat(p).strip(" ;.,") for p in ELLIPSIS2.split(q or "")) if len(s) >= 8]

def in_order(segs, text):
    pos = 0
    for s in segs:
        i = text.find(s, pos)
        if i < 0: return False
        pos = i + len(s)
    return True

KINDS = ("dieu", "appendix", "section", "prose", "footnote")
_LOW = {}
def nlow(n):
    if id(n) not in _LOW: _LOW[id(n)] = nflat(n).lower()
    return _LOW[id(n)]

def orig_case(s, text):
    i = text.lower().find(s.lower())  # .lower() keeps length for Vietnamese letters (casefold may not)
    return text[i:i + len(s)] if i >= 0 else s

def pick_node(nodes, sg, r, block_flat):
    """B1 / verify v3 (from bên B, experiments/H2, debate 3): node holding ALL quote segments (in order, case-insensitive);
    among several prefer the cited block's article, then a node whose opening is shown in the cited block, else the first."""
    lo = [s.lower() for s in sg]; bl = block_flat.lower()
    c = [x for x in nodes if x["kind"] in KINDS and in_order(lo, nlow(x))] or \
        [x for x in nodes if x["kind"] in KINDS and lo[0] in nlow(x)]
    if not c: return None
    art = r.get("article")
    return (next((x for x in c if art and x["article"] == art), None)
            or next((x for x in c if nlow(x)[:300] in bl), None) or c[0])

def verify2(W, js, blocks):
    """round 1 (from dev errors): (a) quotes with '...' verified segment-wise in order; (b) label = tree node that holds the
    quote (whole-doc / header / chunk blocks otherwise give article '' or a chunk-boundary label); (c) Khoản = last 'N. '
    line before the quote inside a Điều node; LLM 'clause' kept only if it is a bare 'Khoản N'."""
    cites, bad = [], 0
    for c in js.get("claims") or []:
        m = re.match(r"B?(\d+)", str(c.get("block", "")))
        if not m or int(m.group(1)) >= len(blocks): bad += 1; continue
        r, t = blocks[int(m.group(1))]; sg = quote_segs(c.get("quote", ""))
        v3 = CFG.get("VERIFY") == "v3"
        if not sg or not (in_order(sg, T.flat(t)) or (v3 and in_order([s.casefold() for s in sg], T.flat(t).casefold()))):
            bad += 1; continue
        k = E.norm_num(r["doc_number"]); n = None
        if k in W.trees and v3:  # debate 3 round 2: B's B1 (experiments/H2) merged
            n = pick_node(W.trees[k]["nodes"], sg, r, T.flat(t))
            if n is not None: sg = [orig_case(sg[0], nflat(n))]  # clause_of/row compare case-sensitively
        elif k in W.trees:
            n = next((x for x in W.trees[k]["nodes"] if x["kind"] in ("dieu", "appendix", "section", "prose", "footnote")
                      and sg[0] in nflat(x)), None)
        if n is not None:
            cr = GP.node_ref(W, k, n); rows = n.get("rows") or []
            if n["kind"] == "dieu":
                cr["clause"] = clause_of(n["text"], sg[0])
            else: cr["clause"] = ""
            row = next((x for x in rows if x["stt"] and sg[0] in T.flat(x["text"])), None)
            if row: cr["row"] = f"STT {row['stt']}"
        else:
            cr = {k2: v for k2, v in r.items() if k2 in ("doc_number", "article", "path", "appendix", "section")}
            lc = str(c.get("clause", "") or "")
            cr["clause"] = lc if re.fullmatch(r"Khoản \d+", lc) else ""
        cites.append({k2: v for k2, v in cr.items() if k2 in ("doc_number", "article", "clause", "path", "appendix", "section", "row")})
    return [dict(x) for x in {json.dumps(c, sort_keys=True, ensure_ascii=False): c for c in cites}.values()], bad

def verify(js, blocks, W=None):
    if CFG.get("VERIFY") in ("v2", "v3"): return verify2(W, js, blocks)
    cites, bad = GP.verify(js, blocks)
    if CFG["CLAUSE_FROM_QUOTE"]:
        cl = {}
        for c in js.get("claims") or []:
            m = re.match(r"B?(\d+)", str(c.get("block", "")))
            if m and int(m.group(1)) < len(blocks) and T.flat(c.get("quote", "")) in T.flat(blocks[int(m.group(1))][1]):
                r, t = blocks[int(m.group(1))]
                d = clause_of(t, c.get("quote", "")) if r.get("article") else ""
                if d: cl[(r["doc_number"], r.get("article", ""), c.get("clause", "") or "")] = d
        for x in cites:
            x["clause"] = cl.get((x["doc_number"], x.get("article", ""), x["clause"]), x["clause"])
    return cites, bad

def run_one(W, method, x, qv):
    q = x["question"]; c = contexts(W, method, q, qv); rec = {"id": x["id"], "method": method, "calls": []}
    if method == "M3" and c["router_prompt"]:
        txt, sec, _ = llm.call(c["router_prompt"]); js = llm.parse_json(txt, CFG.get("PARSE") == "v2") or {}
        ids = [int(m.group(1)) for d in js.get("docs", []) for m in [re.match(r"D?(\d+)", str(d))] if m]
        chosen = [c["cands"][i] for i in ids if i < len(c["cands"])][:CFG["ROUTER_MAX"]]
        rec["calls"].append({"kind": "router", "in_chars": len(c["router_prompt"]), "out_chars": len(txt), "luna_s": round(sec, 1)})
        c = m3_after_router(W, q, qv, c, list(dict.fromkeys(chosen)))
    elif method == "M3":
        c = m3_after_router(W, q, qv, c, c["sel"])
    blocks = c["blocks"]
    if method == "M3":
        reason = "" if c["sel"] else "router: no doc"
        if not reason and c["s1"] < CFG["S1_HARD"]: reason = f"s1<{CFG['S1_HARD']}"
        if not reason:  # province gate only (anchors/low zone are the router's job)
            g = GP.gate(W, q, c["sel"], 1.0); reason = g if g.startswith("province") else ""
    else:
        reason = GP.gate(W, q, c["sel"], c["s1"])
    retrieved = list({json.dumps(r, sort_keys=True, ensure_ascii=False): r for r in
                      [GP.unit_ref(W, u) for u in c["units"][:10]] + [r for r, _ in blocks]}.values())
    rec.update({"answer": "", "cited_refs": [], "retrieved_refs": retrieved, "support_refs": GP.support_refs(W, c["sel"] or []),
                "abstain": bool(reason), "abstain_reason": reason, "s1": round(c["s1"], 4), "sel": [W.dk[k]["so_hieu"] for k in c["sel"] or []],
                "context_chars": sum(len(t) for _, t in blocks), "t_det_ms": round(c["t_det"] * 1000, 1)})
    if not reason:
        p = gen_prompt(q, blocks)
        txt, sec, _ = llm.call(p, effort=CFG["GEN_EFFORT"]); js = llm.parse_json(txt, CFG.get("PARSE") == "v2") or {"answer": txt, "claims": [], "insufficient": False}
        cites, bad = verify(js, blocks, W)
        rec["calls"].append({"kind": "gen", "in_chars": len(p), "out_chars": len(txt), "luna_s": round(sec, 1)})
        rec.update({"answer": js.get("answer", ""), "cited_refs": cites, "bad_claims": bad, "insufficient": bool(js.get("insufficient"))})
        insuff = js.get("insufficient") and not (CFG.get("INSUFF_POLICY") == "claims" and cites)
        if insuff or not cites:
            rec.update({"abstain": True, "abstain_reason": "llm insufficient / no verified quote", "cited_refs": []})
    return rec

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--method", required=True); ap.add_argument("--set", required=True)
    ap.add_argument("--tag", required=True); ap.add_argument("--cfg", default="{}"); ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(); CFG.update(json.loads(a.cfg))
    GP.P.update({"S1_HARD": CFG["S1_HARD"], "S1_LOW": CFG["S1_LOW"]})
    qs = load_set(a.set)[: a.limit or None]
    W = HWorld(); Q, lat = qembed([x["question"] for x in qs])
    def job(x):
        try: return run_one(W, a.method, x, Q[x["question"]])
        except Exception as e: return {"id": x["id"], "method": a.method, "error": str(e)[:300], "cited_refs": [], "retrieved_refs": [], "abstain": True, "calls": []}
    # deterministic parts are timed per question inside run_one; threads only overlap the codex subprocess waits
    with ThreadPoolExecutor(a.workers) as ex: res = list(ex.map(job, qs))
    p = os.path.join(OUT, f"{a.tag}_{a.method}_{a.set}.jsonl")
    with open(p, "w", encoding="utf-8") as f:
        for r in res: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(json.dumps({"out": p, "n": len(res), "errors": sum("error" in r for r in res), "abstained": sum(r["abstain"] for r in res),
                      "world_build_s": round(W.build_s, 1), "slice_build_s": round(W.slice_build_s, 1), "n_slices": len(W.slices),
                      "qembed_local_s_p50": round(float(np.median(lat)), 3) if lat else "cached", "cfg": CFG}, ensure_ascii=False))

if __name__ == "__main__":
    main()
