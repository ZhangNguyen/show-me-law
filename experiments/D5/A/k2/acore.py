r"""Copy of experiments/D5/A/a_core.py (A round 1, A2 = cfg_A2_lean15.json), A's retrieval functions only (from the
"A's changes" marker on, unchanged), wired to B's common (own llm/embedding caches). Patches H.select_docs/assemble; all
flags default off = M2-A-final. Callers must set H._A_Q = question before H.contexts (use ctx())."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
H = C.H; E, T, GP = H.E, H.T, H.GP
qembed_bge = C.qembed_bge
A2 = json.load(open(r"C:\LegalRAG\experiments\D5\A\cfg_A2_lean15.json", encoding="utf-8"))
A3 = json.load(open(r"C:\LegalRAG\experiments\D5\A\cfg_A3.json", encoding="utf-8"))  # D5/A round 3: K2 retrieval

def ctx(W, q, qv):
    H._A_Q = q
    if not hasattr(W, "dorder"):
        W.dorder = {k: [n for n in t["nodes"] if n["kind"] == "dieu" and n["sub"] is None] for k, t in W.trees.items()}
    return H.contexts(W, "M2", q, qv)

# ====================== A's changes (all behind CFG flags, default off) ======================
_orig_select, _orig_assemble, _orig_special = H.select_docs, H.assemble, None

def a_select_docs(W, method, docbest, docorder, bm_docrank, s1):
    sel2 = _orig_select(W, method, docbest, docorder, bm_docrank, s1)
    q = H._A_Q  # set by a_contexts (question text; select_docs has no q param)
    if H.CFG.get("A_TITLE"):  # doc named in the question by its title words (e.g. "Luật Đất đai", "Nghị định về xử phạt ...")
        for k in title_hits(W, q):
            if k not in sel2: sel2.append(k)
    if H.CFG.get("A_DENSE1"):  # the dense top-1 doc defines s1 but can sit at fused rank 3-4 (h2_pa_10): never drop it
        k = max(docbest, key=docbest.get) if docbest else None
        if k is not None and k not in sel2: sel2.insert(1, k)
    if H.CFG.get("A_DOC2") and len(H.subquestions(q)) >= H.CFG.get("DOC2_NSUB", 0):  # 2nd doc: best-ranked doc not yet selected whose own dense score is within DOC2_D of s1
        d = H.CFG.get("DOC2_D", 0.08); n = H.CFG.get("DOC2_N", 1); added = 0
        for k in docorder[1:H.CFG.get("DOC2_TOP", 4)]:
            if added >= n: break
            if k not in sel2 and docbest.get(k, 0) >= s1 - d: sel2.append(k); added += 1
    if H.CFG.get("A_SUBQD"):  # per-part doc ranking (deterministic split, no LLM): a part's top doc joins if not selected
        parts = H.subquestions(q)
        if len(parts) >= 2:
            V = qembed_bge(parts)
            for s in parts:
                _, _, db2, do2, _, s1b = H.rank(W, s, V[s], True, H.found_docs(W, q) or None)
                top = do2[0] if do2 else None
                if top and top not in sel2 and len(sel2) < H.CFG.get("SUBQD_MAX", 4) and db2.get(top, 0) >= s1b - GP.P["DELTA"]: sel2.append(top)
    return sel2[:H.CFG.get("A_MAXDOCS", 99)]

def title_hits(W, q):
    return []

def a_special(W, k):
    """EFFECT3 = old special() (issue + last 'hiệu lực|thi hành' Điều) PLUS the 'hiệu lực' Điều if the old rule took a
    'thi hành' one (QĐ/NQ: last Điều = 'trách nhiệm thi hành'). Adds, never replaces (debate-4 h3_ta_04 lesson)."""
    old = GP.World.special(W, k)
    main = W.dorder[k]
    eff = next((n for n in reversed(main) if H.EFFECT_HL.search(n["lines"][0])), None)
    if eff is not None and all(eff is not n for n in old): old = old + [eff]
    if H.CFG.get("A_TRANS"):
        tr = next((n for n in main if H.TRANS.search(n["lines"][0])), None)
        if tr is not None and all(tr is not n for n in old): old = old + [tr]
    return old

def a_contexts(W, q, qv):
    H._A_Q = q
    c = H.contexts(W, "M2", q, qv)
    return c

def a_assemble(W, q, units, cbu, sel2, use_slices, s1=1.0):
    cfg = H.CFG
    top1 = cfg["TOP1"]
    if cfg.get("A_DEEP") and len(H.subquestions(q)) >= cfg.get("DEEP_NSUB", 2): cfg["TOP1"] = cfg.get("DEEP_K", 8)
    sp = W.special
    if cfg.get("A_EFF"): W.special = lambda k: a_special(W, k)
    try: blocks = _orig_assemble(W, q, units, cbu, sel2, use_slices, s1)
    finally: cfg["TOP1"] = top1; W.special = sp
    if cfg.get("A_DEEP2") or cfg.get("A_TOPN2B"): blocks = lean_extra(W, q, units, cbu, sel2, blocks)
    return blocks

def lean_extra(W, q, units, cbu, sel2, blocks):
    """token-lean depth: extra Điều appended with a small per-unit cap instead of UNIT_CAP 6000.
    A_DEEP2: top doc, unit ranks TOP1..DEEP_K-1 (multi-part questions only). A_TOPN2B: 2nd-ranked unit of each other doc."""
    cfg = H.CFG; whole = {E.norm_num(r["doc_number"]) for r, _ in blocks if r.get("path") == "toàn văn"}
    have = {(E.norm_num(r["doc_number"]), r.get("article", "")) for r, _ in blocks}
    picks = []
    if cfg.get("A_DEEP2") and sel2 and sel2[0] not in whole and len(H.subquestions(q)) >= cfg.get("DEEP_NSUB", 2):
        picks += [(u, cfg.get("DEEP_CAP", 1500)) for u in [u for u in units if u[0] == sel2[0]][cfg["TOP1"]:cfg.get("DEEP_K", 8)]]
    if cfg.get("A_TOPN2B"):
        for k in sel2[1:]:
            if k not in whole: picks += [(u, cfg.get("TOPN2_CAP", 1500)) for u in [u for u in units if u[0] == k][cfg["TOPN"]:cfg["TOPN"] + 1]]
    for u, cap in picks:
        r = GP.unit_ref(W, u)
        if (u[0], r["article"]) in have: continue
        have.add((u[0], r["article"]))
        blocks.append((r, GP.ranked_text(W.texts, cbu.get(u, []) + [i for i in W.by_unit[u] if i not in cbu.get(u, [])], cap)))
    return blocks

H.select_docs, H.assemble = a_select_docs, a_assemble

def contexts(W, q, qv): return a_contexts(W, q, qv)
