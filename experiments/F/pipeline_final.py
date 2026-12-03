r"""Agent F, final pipeline (round 2). Input: jsonl of {id, question}. Output: jsonl in scripts/eval/score.py format + extras.

  python C:\AI\LegalRAG\experiments\F\pipeline_final.py --in Q.jsonl --out OUT.jsonl                (context-only, 0 LLM)
  python C:\AI\LegalRAG\experiments\F\pipeline_final.py --in Q.jsonl --out OUT.jsonl --llm MODEL [--max-requests 3]

Only the `question` field of the input is read (gold fields are ignored). Query embedding: OpenRouter qwen3-embedding-8b
(same model as the cached corpus), MRL-truncated to 1024 dims (Vectorize limit 1536). Cost ~0.0000004 USD/question.

Pipeline (all deterministic except the optional single LLM call):
  1 route    : số hiệu regex -> restrict to that doc; else dense over the corpus chunks (C's cache) -> node + doc scores
  2 gate     : zone = refuse if s1 < T_REFUSE or province scope mismatch; low if s1 < T_LOW; else normal
  3 context  : top-5 nodes  +  per selected doc (doc best >= s1-DELTA, <=3; + docs linked by số hiệu within DELTA_REL,
               <=4): header, issuing Điều, effect Điều, its top-2 nodes, intra-doc xref (<=3), VBHN footnotes,
               amendment operations of amending docs, whole text if doc <= SHORT chars, lexical zoom (BM25 over tree
               nodes incl. sub-sections of long Điều) in selected docs and top-3 docs, rendered as a window around the
               best-matching lines. Every block carries [node_id | deterministic citation label].
  4 generate : (--llm) one call, JSON {answer, claims[{node_id, quote}], insufficient}; quotes verified verbatim; citation
               labels come from the node, never from the LLM; failed verification -> one retry with whole selected docs.
Output fields: id, answer, cited_refs, retrieved_refs (ranked: dense nodes first), context_refs, context, zone, s1,
               abstain, tokens_est, ms. Context-only mode: cited_refs = [] if zone == refuse else [top-1 node] (extractive
               placeholder so score.py's abstain_no_cite reflects the gate).
"""
import os, sys, json, re, time, argparse, math, urllib.request
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "c_copy"))
import tree as T
import exp1_bm25 as E, exp3_v2 as X

DIMS, DELTA, DELTA_REL, MAXDOCS, SHORT, OPSCAP, ZOOM, CAP, ZCAP = 1024, 0.04, 0.12, 4, 12000, 4000, 2, 6000, 1500
T_REFUSE, T_LOW = 0.50, 0.62  # calibrated at 1024 dims in exp_r2_gate.py (see F_round2.md); province check has no params
EFFECT = re.compile(r"hiệu lực|thi hành", re.I)
ISSUE = re.compile(r"kèm theo|Phụ lục|Danh mục|ban hành|Công bố|phê duyệt", re.I)
AMENDING = re.compile(r"sửa đổi|bổ sung|bãi bỏ|thay thế", re.I)
OPS = re.compile(r"^(\d+\.\s*|[a-zđ]\)\s*)?(Sửa đổi|Bổ sung|Thay thế|Bãi bỏ|Thay cụm từ|Điều chỉnh)")
XREF = re.compile(r"\bĐiều\s+(\d+[a-zđ]?)\b(?!\s*(?:của\s+)?(?:Luật|Nghị định|Thông tư|Quyết định|Nghị quyết|Bộ luật))")

# ---------------- province scope (34 provinces after the 2025 merger + old names) ----------------
NEW = ["Hà Nội", "Huế", "Lai Châu", "Điện Biên", "Sơn La", "Lạng Sơn", "Quảng Ninh", "Thanh Hóa", "Nghệ An", "Hà Tĩnh",
       "Cao Bằng", "Tuyên Quang", "Lào Cai", "Thái Nguyên", "Phú Thọ", "Bắc Ninh", "Hưng Yên", "Hải Phòng", "Ninh Bình",
       "Quảng Trị", "Đà Nẵng", "Quảng Ngãi", "Gia Lai", "Khánh Hòa", "Lâm Đồng", "Đắk Lắk", "Hồ Chí Minh", "Đồng Nai",
       "Tây Ninh", "Cần Thơ", "Vĩnh Long", "Đồng Tháp", "Cà Mau", "An Giang"]
OLD = {"Hà Giang": "Tuyên Quang", "Yên Bái": "Lào Cai", "Bắc Kạn": "Thái Nguyên", "Vĩnh Phúc": "Phú Thọ", "Hòa Bình": "Phú Thọ",
       "Bắc Giang": "Bắc Ninh", "Thái Bình": "Hưng Yên", "Hải Dương": "Hải Phòng", "Hà Nam": "Ninh Bình", "Nam Định": "Ninh Bình",
       "Quảng Bình": "Quảng Trị", "Quảng Nam": "Đà Nẵng", "Kon Tum": "Quảng Ngãi", "Bình Định": "Gia Lai", "Ninh Thuận": "Khánh Hòa",
       "Đắk Nông": "Lâm Đồng", "Bình Thuận": "Lâm Đồng", "Phú Yên": "Đắk Lắk", "Bình Dương": "Hồ Chí Minh", "Bà Rịa": "Hồ Chí Minh",
       "Vũng Tàu": "Hồ Chí Minh", "Bình Phước": "Đồng Nai", "Long An": "Tây Ninh", "Sóc Trăng": "Cần Thơ", "Hậu Giang": "Cần Thơ",
       "Bến Tre": "Vĩnh Long", "Trà Vinh": "Vĩnh Long", "Tiền Giang": "Đồng Tháp", "Bạc Liêu": "Cà Mau", "Kiên Giang": "An Giang",
       "TP.HCM": "Hồ Chí Minh", "TP. HCM": "Hồ Chí Minh", "Sài Gòn": "Hồ Chí Minh", "Thừa Thiên Huế": "Huế"}
def _strip(s):
    import unicodedata
    s = unicodedata.normalize("NFKC", s or "").replace("Đ", "D").replace("đ", "d")
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
def _k(s): return " " + " ".join(re.sub(r"[\W_]+", " ", _strip(s).lower()).split()) + " "
ALIAS = {_k(k): v for k, v in {**{p: p for p in NEW}, **OLD}.items()}
def provinces(text):
    t = _k(text); return {v for k, v in ALIAS.items() if k in t}

def unitnorm(a): return a / np.linalg.norm(a, axis=-1, keepdims=True)

class Corpus:
    def __init__(s):
        t0 = time.perf_counter()
        s.docs, s.idx, s.texts, M = X.build()
        s.M = unitnorm(M[:, :DIMS]).astype(np.float32)
        s.dk = {d["key"]: d for d in s.docs}; s.allkeys = set(s.dk)
        s.trees = {d["key"]: T.parse(os.path.join(E.RAW, d["file"])) for d in s.docs}
        s.nodes = {}  # node_id -> node (with 'key', 'id')
        for k, t in s.trees.items():
            for i, n in enumerate(t["nodes"]):
                n["key"], n["id"] = k, f"{k}#{i}"; n["flat"] = T.flat(n["text"]); s.nodes[n["id"]] = n
        s.full = {k: "\n".join(n["text"] for n in t["nodes"] if n["kind"] not in ("subsec", "tail")) for k, t in s.trees.items()}
        s.chunk_doc = np.array([m["key"] for m in s.idx.meta])
        s.chunk_node = []  # C chunk -> tree node containing its opening text (shorter prefixes, then the previous chunk's node)
        for i, m in enumerate(s.idx.meta):
            body = T.flat(s.texts[i].split("\n", 1)[-1]); hit = None
            for L in (200, 80, 40):
                pre = body[:L]
                hit = next((n for n in s.trees[m["key"]]["nodes"] if n["kind"] not in ("subsec", "tail") and pre and pre in n["flat"]), None)
                if hit: break
            prev = s.chunk_node[-1][-1] if i and s.idx.meta[i - 1]["key"] == m["key"] else s.trees[m["key"]]["nodes"][0]["id"]
            ids = [hit["id"] if hit else prev]
            tail = body[-80:]  # chunk running past its node (short last Điều + PHỤ LỤC): the tail node comes first
            if hit and tail and tail not in hit["flat"]:
                th = next((n for n in s.trees[m["key"]]["nodes"] if n["kind"] not in ("subsec", "tail") and tail in n["flat"]), None)
                if th: ids = [th["id"], hit["id"]]
            s.chunk_node.append(ids)
        for k, t in s.trees.items():  # table rows become zoom-able pseudo nodes (header row + row), cited like their parent
            for n in list(t["nodes"]):
                for j, r in enumerate(n.get("rows", [])):
                    rid = f"{n['id']}/r{j}"
                    s.nodes[rid] = {**{x: n[x] for x in ("key", "doc", "sub", "article")}, "id": rid, "kind": "row", "rows": [],
                                    "label": n["label"], "path": n["path"] + (f" › STT {r['stt']}" if r["stt"] else f" › dòng {j + 1}"),
                                    "lines": [r["header"], r["text"]] if r["header"] else [r["text"]], "parent_id": n["id"]}
                    s.nodes[rid]["text"] = "\n".join(s.nodes[rid]["lines"]); s.nodes[rid]["flat"] = T.flat(s.nodes[rid]["text"])
        for k, t in s.trees.items():  # child sections (path prefix) so a short heading node can show its sub-items
            secs = [n for n in t["nodes"] if n["kind"] in ("section", "prose")]
            for j, n in enumerate(secs):  # children: deeper path, or numbered sub-items "1.1, 1.2" that follow heading "1"
                last = n["path"].split(" › ")[-1]; kids = []
                for m in secs[j + 1:]:
                    ml = m["path"].split(" › ")[-1]
                    if m["path"].startswith(n["path"] + " › ") or (re.fullmatch(r"\d+", last) and ml.startswith(last + ".")): kids.append(m)
                    else: break
                n["children"] = kids
        s.refs = {k: ({E.norm_num(m.group(0)) for m in E.NUM_RE.finditer(t)} & s.allkeys) - {k} for k, t in s.full.items()}
        s.cited_by = {}
        for k, rs in s.refs.items():
            for r in rs: s.cited_by.setdefault(r, set()).add(k)
        s.bm = E.BM25(); s.bm_ids = []
        for nid, n in s.nodes.items():
            if n["kind"] in ("dieu", "section", "appendix", "prose", "footnote", "subsec", "row") and n["text"]:
                s.bm.add(n["text"][:8000], {"key": n["key"]}); s.bm_ids.append(nid)
        N = len(s.bm.dl); IDF.update({t: math.log(1 + N / (1 + len(p))) for t, p in s.bm.post.items()})
        s.prov = {}
        for k, t in s.trees.items():
            head = " ".join(t["nodes"][0]["lines"][:3]).upper()
            s.prov[k] = None if not ("ỦY BAN NHÂN DÂN" in head or "HỘI ĐỒNG NHÂN DÂN" in head) else (provinces(head.split("CỘNG HÒA")[0]) or {"?"})
        s.load_s = round(time.perf_counter() - t0, 1)

    # ---- helpers on nodes ----
    def ref(s, n, clause=""):
        """Citation in the orchestrator's convention: VBHN cites the VBHN itself; appendix/table content -> article = issuing
        Điều + appendix (+ row 'STT n'); attachment / doc without Điều (KH, TB, CĐ, CT, NQ phiên họp, Chiến lược kèm theo
        written as prose) -> article '' + section."""
        r = {"doc_number": s.trees[n["key"]]["so_hieu"], "article": n["article"], "clause": clause, "path": n["path"], "node_id": n["id"]}
        parts = (n["path"] or "").split(" › ")
        if n["kind"] == "prose":
            r.update(article="", section=n["path"])
        elif n["kind"] in ("appendix", "section", "row"):
            root = parts[0]; rest = " › ".join(p for p in parts[1:] if not p.startswith(("STT", "dòng")))
            parent = s.nodes.get(n.get("parent_id", ""), n)
            tabular = bool(parent.get("rows")) or n["kind"] == "row"
            if re.match(r"(?i)(phụ lục|danh mục|biểu|mẫu)", root) or tabular:
                r.update(appendix=root)
                if rest: r["section"] = rest
                if n["kind"] == "row" and parts[-1].startswith("STT"): r["row"] = parts[-1]
            else:
                r.update(article="", section=" › ".join(parts))
        elif n["kind"] == "subsec":
            r["section"] = " › ".join(parts[1:])
        return r
    def main_dieus(s, k): return [n for n in s.trees[k]["nodes"] if n["kind"] == "dieu" and n["sub"] is None]
    def special(s, k):
        main = s.main_dieus(k)
        iss = next((n for n in main if ISSUE.search(n["lines"][0])), None)
        eff = next((n for n in reversed(main) if "hiệu lực" in n["lines"][0].lower()), None) or \
              next((n for n in reversed(main) if EFFECT.search(n["lines"][0])), None)  # "hiệu lực" beats "trách nhiệm thi hành"
        return [n for n in (iss, eff) if n is not None]
    def xrefs(s, n):
        same = [m for m in s.trees[n["key"]]["nodes"] if m["kind"] == "dieu" and m["sub"] == n["sub"]]
        nums = XREF.findall(n["text"])
        return [m for num in dict.fromkeys(nums) for m in same if m["article"] == f"Điều {num}" and m is not n][:3]
    def footnotes(s, n):
        marks = set(re.findall(r"\[(\d+)\]", n["text"]))
        return [m for m in s.trees[n["key"]]["nodes"] if m["kind"] == "footnote" and m["label"][1:-1] in marks]

IDF = {}
def window(n, q, cap, chunks=None, texts=None):
    """Whole node if short (a short section also shows its child sections); else its retrieved chunk windows (dense rank
    order); else lines around the best idf-weighted lexical match with the question."""
    if len(n["text"]) <= cap:
        txt = n["text"]
        for m in n.get("children", []):
            if len(txt) + len(m["text"]) > cap: break
            txt += "\n" + m["text"]
        for i in (chunks or [])[:2]:  # a retrieved chunk that runs past the node (Điều cuối + phụ lục) keeps its overflow
            b = texts[i].split("\n", 1)[-1]
            if T.flat(b) not in n["flat"] and len(txt) + len(b) <= 2 * cap: txt += "\n…\n" + b
        return txt
    if chunks:
        out, size = [], 0
        for i in chunks:
            b = texts[i].split("\n", 1)[-1]
            if size + len(b) > cap and out: break
            out.append(b[:cap]); size += len(b)
        return (n["lines"][0] + "\n…\n" if not out[0].startswith(n["lines"][0][:30]) else "") + "\n…\n".join(out)
    qt = set(E.toks(q)); L = n["lines"]
    sc = [sum(IDF.get(t, 1.0) for t in qt & set(E.toks(l))) for l in L]
    best = int(np.argmax([sum(sc[max(0, i - 2): i + 3]) for i in range(len(L))]))
    lo = hi = best; size = len(L[best])
    while size < cap and (lo > 0 or hi < len(L) - 1):
        if hi < len(L) - 1: hi += 1; size += len(L[hi]) + 1
        if lo > 0 and size < cap: lo -= 1; size += len(L[lo]) + 1
    return ("" if lo == 0 else L[0] + "\n…\n") + "\n".join(L[lo:hi + 1])[:cap]

def line_zoom(C, k, q, w=4):
    """Best w-line window of a document by idf-weighted overlap with the question; cited as the deepest node holding it."""
    qt = set(E.toks(q)); L = [(n, l) for n in C.trees[k]["nodes"] if n["kind"] not in ("subsec", "tail", "preamble") for l in n["lines"]]
    if not L: return None
    sc = [sum(IDF.get(t, 1.0) for t in qt & set(E.toks(l))) for _, l in L]
    best = max(range(len(L)), key=lambda i: sum(sc[i:i + w]))
    lines = [l for _, l in L[best:best + w]]
    deep = [m for m in C.trees[k]["nodes"] if m["kind"] == "subsec" and L[best][1] in m["lines"]]
    host = min(deep, key=lambda m: len(m["text"])) if deep else L[best][0]
    return host, "\n".join(lines)[:1200]

def label(C, n):
    r = C.ref(n); return f"{r['doc_number']} › {n['path'] or n['label']}" + (f" (trích dẫn: {r['article']})" if r["article"] and r["article"] not in (n["path"] or "") else "")

def retrieve(C, q, qv, exclude=frozenset()):
    sims = C.M @ qv
    if exclude: sims = np.where(np.isin(C.chunk_doc, list(exclude)), -1.0, sims)
    found = {E.norm_num(m.group(0)) for m in E.NUM_RE.finditer(q)} & (C.allkeys - set(exclude))
    if found: sims = np.where(np.isin(C.chunk_doc, list(found)), sims, -1.0)
    order = np.argsort(-sims)[:300]
    docbest, nodes, C.node_chunks = {}, [], {}
    for i in order:
        docbest.setdefault(C.chunk_doc[i], float(sims[i]))
        for nid in C.chunk_node[i]:
            if nid not in nodes: nodes.append(nid)
            C.node_chunks.setdefault(nid, []).append(int(i))
    return nodes, docbest, float(sims[order[0]]), bool(found)

# Mechanisms switched off by default: node-level zoom and whole-short-doc lost 0/95 questions when removed (r2_ablation.json,
# r2_greedy.json) and cost ~1.6k tokens p50. xref/footnotes/header are also redundant on this dev set but are kept:
# prior evidence (debate 1, valid_026) + they carry the validity header. exp_r2_ablation.py overrides this set.
OFF = {"nodezoom", "short"}
TOKCAP = None  # set by exp_r3; see F_round3.md
def assemble(C, q, nodes, docbest, whole=False):
    ranked = sorted(docbest, key=lambda k: -docbest[k]); s1 = docbest[ranked[0]]
    sel = [k for k in ranked[:3] if docbest[k] >= s1 - DELTA] or ranked[:1]
    for k in ([] if "link" in OFF else list(sel)):
        for r in sorted(C.refs[k] | C.cited_by.get(k, set())):
            if r not in sel and r in docbest and docbest[r] >= s1 - DELTA_REL: sel.append(r)
    sel = sel[:MAXDOCS]
    blocks, used = [], set()
    pri = []  # trimming priority per block (0 = never trimmed); see TOKCAP
    def add(n, text=None, cap=CAP, p=2):
        if n["id"] in used: return
        if n["kind"] == "subsec" and C.trees[n["key"]]["nodes"][n["parent"]]["id"] in used and len(C.trees[n["key"]]["nodes"][n["parent"]]["text"]) <= cap: return
        used.add(n["id"]); blocks.append((n, text if text is not None else window(n, q, cap, C.node_chunks.get(n["id"]), C.texts))); pri.append(p)
    for nid in nodes[:5]: add(C.nodes[nid], p=0)                                   # C_base core: top-5 nodes
    for j, k in enumerate(sel):
        t = C.trees[k]
        if whole or ("short" not in OFF and len(C.full[k]) <= SHORT):                                  # short doc (or escalation): read whole
            for n in t["nodes"]:
                if n["kind"] not in ("subsec", "tail"): add(n, n["text"], cap=10 ** 9)
            continue
        if "header" not in OFF: add(t["nodes"][0], t["nodes"][0]["text"][:1500], p=1 if j == 0 else 2)  # header
        for n in ([] if "special" in OFF else C.special(k)): add(n, cap=2500, p=1)  # issuing + effect Điều
        for nid in ([] if "perdoc" in OFF else [x for x in nodes if C.nodes[x]["key"] == k][:2]): add(C.nodes[nid])
        trich = " ".join(l for l in t["nodes"][0]["lines"][:15] if l.isupper() and len(l) > 8)
        if "ops" not in OFF and AMENDING.search(trich):                                            # amendment operations
            ops = [l for n in C.main_dieus(k) for l in n["lines"] if OPS.match(l)]
            if ops: blocks.append(({**C.main_dieus(k)[0], "id": k + "#ops", "path": "thao tác sửa đổi"}, "\n".join(ops)[:OPSCAP])); pri.append(1)
    for n, _ in list(blocks):                                                 # xref + VBHN footnotes of included Điều
        if n["kind"] == "dieu":
            for m in ([] if "xref" in OFF else C.xrefs(n)): add(m, p=3)
            for m in ([] if "fn" in OFF else C.footnotes(n)): add(m, p=3)
    zoom_docs = [k for k in dict.fromkeys(sel + ranked[:3]) if len(C.full[k]) > SHORT or k not in sel]
    for k in zoom_docs:                                                       # lexical zoom inside long / near docs
        for i, _ in ([] if "nodezoom" in OFF else C.bm.search(q, ZOOM, {k})):
            n = C.nodes[C.bm_ids[i]]
            if n["id"] not in used: used.add(n["id"]); blocks.append((n, window(n, q, ZCAP))); pri.append(4)  # lexical window, not dense chunks
        z = None if "linezoom" in OFF else line_zoom(C, k, q)                                                 # best 4-line window of the doc (bullets deep in Mục)
        if z and z[0]["id"] + "~z" not in used: used.add(z[0]["id"] + "~z"); blocks.append(z); pri.append(3 if k in sel else 4)
    if TOKCAP and not whole:  # hard token ceiling: drop highest-priority-number blocks, latest first, never the top-5 core
        size = sum(len(t) for _, t in blocks) / 3
        for i in sorted(range(len(blocks)), key=lambda i: (-pri[i], -i)):
            if size <= TOKCAP or pri[i] == 0: break
            size -= len(blocks[i][1]) / 3; blocks[i] = None
        blocks = [b for b in blocks if b is not None]
    ctx = "\n\n".join(f"[{n['id']} | {label(C, n)}]\n{txt}" for n, txt in blocks)
    return ctx, blocks, sel, s1

# Agent G's anchor check (G2b v1, experiments/G/g2_postproc.py): proper-name / name+number / out-of-vocabulary ASCII
# anchors of the question must appear in the top-2 documents.
ANCH = [re.compile(r"\b[A-ZĐ][\wÀ-ỹ]*(?:\s+[a-zà-ỹ]+)?\s+\d+\b"), re.compile(r"(?<![.?!]\s)(?<!^)\b(?:[A-ZĐ][a-zà-ỹđ]+\b[ ]?){2,}")]
STOP_CAP = {"Nhà", "Tôi", "Mình", "Ở", "Theo", "Trong", "Công", "Gia", "Chồng", "Doanh", "Ngân", "Quy", "Hộ", "Nếu", "Đến", "Bầu", "Trường", "Hiện", "Ngoài", "Làm", "Bộ"}
DOCWORD = re.compile(r"^(Thông tư|Nghị định|Quyết định|Nghị quyết|Luật|Bộ luật|QĐ|NĐ|TT|NQ|Mẫu|Điều|Khoản|Phụ lục|Chỉ thị|Công văn|Kế hoạch|TNDN|Đường bộ)(?=\s)")
def anchor_missing(C, q, docbest):
    a = set()
    for rx in ANCH:
        for m in rx.finditer(q):
            x = m.group(0).strip()
            if x.split()[0] in STOP_CAP: x = " ".join(x.split()[1:])
            if len(x.split()) >= 2 and not DOCWORD.match(x) and not re.search(r"năm \d{4}$", x): a.add(x)
    if not hasattr(C, "_vocab"): C._vocab = {w for t in C.full.values() for w in re.findall(r"\w+", t.lower())}
    a |= {w for w in re.findall(r"\w+", q) if re.fullmatch(r"[a-z]{4,}", w) and w not in C._vocab}
    txt = T.norm(" ".join(C.full[k] for k in sorted(docbest, key=lambda k: -docbest[k])[:2])).lower()
    return sorted(x for x in a if T.norm(x).lower() not in txt)

def gate(C, q, s1, sel, docbest):
    """refuse: s1 < T_REFUSE, province mismatch, or (anchor missing AND s1 < T_LOW); low: s1 < T_LOW or anchor missing."""
    qp = provinces(q)
    scope_ok = (not qp) or any(C.prov[k] is None or C.prov[k] == {"?"} or (C.prov[k] & qp) for k in sel)
    miss = anchor_missing(C, q, docbest)
    if s1 < T_REFUSE or not scope_ok or (miss and s1 < T_LOW): zone = "refuse"
    elif s1 < T_LOW or miss: zone = "low"
    else: zone = "normal"
    return zone, scope_ok, miss

# ---------------- optional LLM ----------------
PROMPT = """Bạn là trợ lý pháp lý Việt Nam. Chỉ dùng các đoạn văn bản dưới đây (mỗi đoạn có nhãn [node_id | nhãn]).
Trả về DUY NHẤT một JSON: {"answer": "...", "claims": [{"node_id": "...", "quote": "trích NGUYÊN VĂN, liền mạch, 10-200 ký tự, từ đoạn đó"}], "insufficient": false}
- Mỗi ý trong answer phải có ít nhất một claim. Trích cả Điều hiệu lực nếu nêu ngày hiệu lực.
- Nếu các đoạn không đủ căn cứ (khác địa phương, khác đối tượng, không có số liệu), đặt "insufficient": true, answer = "Không tìm thấy căn cứ trong dữ liệu", claims = [].
CÂU HỎI: {q}
{zone_note}
CÁC ĐOẠN:
{ctx}"""

def call_llm(model, prompt):
    key = os.environ["OPENROUTER_API_KEY"]
    req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions",
                                 json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0}).encode(),
                                 {"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    t = time.perf_counter(); r = json.load(urllib.request.urlopen(req, timeout=180))
    if "choices" not in r: raise RuntimeError(str(r)[:300])
    return r["choices"][0]["message"]["content"] or "", r.get("usage", {}), time.perf_counter() - t

def verify(C, js, blocks):
    """quote must be a verbatim substring of the cited node's rendered block; labels come from the node."""
    shown = {n["id"]: (n, T.flat(txt)) for n, txt in blocks}
    cited, bad = [], 0
    for c in js.get("claims", []) or []:
        nid, quote = c.get("node_id", ""), T.flat(c.get("quote", ""))
        if nid not in shown or len(quote) < 8 or quote not in shown[nid][1]: bad += 1; continue
        n = shown[nid][0]; kh = ""
        for l in n.get("lines", []):
            m = re.match(r"^(\d+)\.\s", l)
            if m and n["kind"] == "dieu": kh = f"Khoản {m.group(1)}"
            if quote[:40] in T.flat(l): break
        else: kh = ""
        cited.append(C.ref(n, kh) | {"quote": c.get("quote", "")})
    return cited, bad

def embed(texts):
    key = os.environ["OPENROUTER_API_KEY"]
    req = urllib.request.Request("https://openrouter.ai/api/v1/embeddings", json.dumps({"model": "qwen/qwen3-embedding-8b", "input": texts}).encode(),
                                 {"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    for a in range(4):
        try:
            r = json.load(urllib.request.urlopen(req, timeout=120)); break
        except Exception:
            if a == 3: raise
            time.sleep(2 ** a)
    v = np.array([d["embedding"] for d in sorted(r["data"], key=lambda d: d["index"])], dtype=np.float32)
    return unitnorm(v[:, :DIMS]), float(r.get("usage", {}).get("cost", 0) or 0)

def run_one(C, q, qv, llm=None, budget=None, exclude=frozenset()):
    t0 = time.perf_counter()
    nodes, docbest, s1, by_number = retrieve(C, q["question"], qv, exclude)
    ctx, blocks, sel, s1 = assemble(C, q["question"], nodes, docbest)
    zone, scope_ok, miss = gate(C, q["question"], s1, sel, docbest)
    if by_number and zone == "refuse" and scope_ok: zone = "normal"  # explicit số hiệu: the doc exists, never refuse on score
    ms = round((time.perf_counter() - t0) * 1000, 1)
    out = {"id": q["id"], "zone": zone, "s1": round(s1, 3), "scope_ok": scope_ok, "anchors_missing": miss, "selected_docs": [C.trees[k]["so_hieu"] for k in sel],
           "retrieved_refs": [C.ref(C.nodes[n]) for n in nodes[:10]], "context_refs": [C.ref(n) for n, _ in blocks if "#ops" not in n["id"]],
           "context": ctx, "tokens_est": len(ctx) // 3, "ms_retrieve_assemble": ms, "abstain": zone == "refuse"}
    if llm is None or zone == "refuse" or (budget is not None and budget[0] <= 0):
        out["answer"] = "Không tìm thấy căn cứ trong dữ liệu" if zone == "refuse" else ""
        out["cited_refs"] = [] if zone == "refuse" else [C.ref(C.nodes[nodes[0]])]
        out["mode"] = "context_only"
        return out
    note = "LƯU Ý: độ tin cậy truy hồi THẤP, chỉ trả lời nếu có trích dẫn nguyên văn rõ ràng." if zone == "low" else ""
    for attempt in range(2):
        budget[0] -= 1
        txt, usage, sec = call_llm(llm, PROMPT.replace("{q}", q["question"]).replace("{zone_note}", note).replace("{ctx}", ctx))
        try: js = json.loads(txt[txt.index("{"): txt.rindex("}") + 1])
        except Exception: js = {"answer": txt, "claims": []}
        cited, bad = verify(C, js, blocks)
        out.update({"answer": js.get("answer", ""), "cited_refs": cited, "insufficient": bool(js.get("insufficient")), "bad_quotes": bad,
                    "llm_s": round(sec, 2), "usage": usage, "mode": "llm", "attempt": attempt + 1})
        if js.get("insufficient") or (cited and bad == 0) or budget[0] <= 0: break
        ctx, blocks, _, _ = assemble(C, q["question"], nodes, docbest, whole=True)  # escalation only on failed verification
    if out.get("insufficient") or not out["cited_refs"]:
        out["abstain"] = True; out["cited_refs"] = []
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--in", dest="inp", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--llm", default=None); ap.add_argument("--max-requests", type=int, default=3)
    a = ap.parse_args()
    qs = [{"id": d["id"], "question": d["question"]} for d in (json.loads(l) for l in open(a.inp, encoding="utf-8") if l.strip())]
    C = Corpus()
    cache = os.path.join(HERE, "qemb.npz"); Q = dict(np.load(cache)) if os.path.exists(cache) else {}
    known = {k: unitnorm(v[:DIMS]) for k, v in Q.items()}
    todo = [q for q in qs if q["id"] not in known or not os.environ.get("F_USE_QCACHE")]
    cost = 0.0
    for i in range(0, len(todo), 32):
        V, c = embed([q["question"] for q in todo[i:i + 32]]); cost += c
        known.update({q["id"]: v for q, v in zip(todo[i:i + 32], V)})
    budget = [a.max_requests]
    with open(a.out, "w", encoding="utf-8") as f:
        for q in qs:
            try:
                o = run_one(C, q, known[q["id"]], a.llm, budget)
            except Exception as e:  # 429 / quota: keep context-only output for the rest
                print("LLM error, switching to context-only:", str(e)[:200]); a.llm = None
                o = run_one(C, q, known[q["id"]])
            f.write(json.dumps(o, ensure_ascii=False) + "\n")
    print(json.dumps({"n": len(qs), "corpus_load_s": C.load_s, "embed_cost_usd": cost, "llm_requests_used": a.max_requests - budget[0]}))

if __name__ == "__main__":
    main()
