r"""Debate 6 final runner core (copy of D6/B/k1 = D5/final + retry on cache replace). dev sets incl. dev6; holdout6 only via enable_blind().
Debate 5 final (shared runner core). Frozen configs on one World:
  base = M2-A-final (FROZEN_d4.json), bge-m3, prompt v2, strict abstain
  K1   = base retrieval + P2 (keep an `insufficient` answer only with >= 2 verified cites; C round 2)
         + R (B: if pass 1 says insufficient or has no verified quote -> pass 2 = TOP1 20 / TOPN 5 context + expansion by
         sub-questions <= 9000 chars, no token cap; final = pass 2 under P2, else pass 1 under P2)
  K2   = A3 retrieval (cfg_A3.json, A's functions copied below unchanged) + P2 + R
retrieved_refs reported with refs=expand (C): a 'toàn văn' block is reported as its Điều in dense rank order.
experiments/H is imported READ-ONLY; LLM cache = final/llm_cache.json, query embeddings = final/qemb_bge_final.npz (atomic)."""
import os, sys, json, hashlib, threading, urllib.request
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import llm  # noqa: E402  final/llm.py -> sys.modules["llm"] before h_core, so h_core never touches the H cache
H_DIR = r"C:\LegalRAG\experiments\H"
sys.path.insert(0, os.path.join(H_DIR, "vendor")); sys.path.insert(0, H_DIR)
import h_core as H  # noqa: E402
assert H.llm is llm and llm.CACHE_P.startswith(HERE)
E, T, GP = H.E, H.T, H.GP
H.SETS.update({"holdout4": ["holdout4_blind.jsonl"], "holdout3": ["holdout3_blind.jsonl"]})
H.SETS["dev5"] = H.SETS["dev4"] + ["holdout3_blind.jsonl", "holdout4_blind.jsonl"]
H.SETS["holdout5"] = ["holdout5_blind.jsonl"]; H.SETS["dev6"] = H.SETS["dev5"] + ["holdout5_blind.jsonl"]  # D6: holdout5 is dev
BLIND = {"holdout6": ["holdout6_blind.jsonl"], "holdout7": ["holdout7_blind.jsonl"]}  # registered only by enable_blind() (run_final.py --final); never read otherwise
def enable_blind(): H.SETS.update(BLIND)

FROZEN_M2 = json.load(open(os.path.join(H_DIR, "runs", "FROZEN_d4.json"), encoding="utf-8"))["configs"]["M2-A-final"]["cfg"]
A3 = json.load(open(os.path.join(HERE, "cfg_A3.json"), encoding="utf-8"))
CONFIGS = {"base": {"ret": {}, "policy": "strict", "rescue": False},
           "K1": {"ret": {}, "policy": "P2", "rescue": True},
           "K2": {"ret": A3, "policy": "P2", "rescue": True},
           # D6 (A round 2 §2): K1 answers unchanged; Jev runs in parallel with pass 1 and, if miss_en >= tau, pass 2 starts at once
           "S-J60": {"ret": {}, "policy": "P2", "rescue": True,
                     "jev": {"model": "typesafe/jev-1.14", "keys": ["miss_en", "suff_en", "cov_en"], "flag": "miss_en", "tau": 0.6,
                             "head": 160, "maxb": 12, "timeout_s": 3.0}}}
# D7: K1 with generation by gpt-6.1-terra effort medium (run_final sets GEN_MODEL/GEN_EFFORT; llm.call swaps default-model calls only, judge unchanged)
CONFIGS["K1T"] = dict(CONFIGS["K1"])
# D7/prompt (2026-12-02, written once before any result): v6 = v2 with the refusal rule narrowed to "no block answers any part";
# partial answers allowed with the missing part stated. Installed in H's unused "v3" slot (K1 uses v2), so only K1P/K1PS see it.
PROMPT_V6 = """Bạn là trợ lý pháp lý. CHỈ dùng các khối ngữ cảnh dưới đây (mỗi khối có mã [B#] và nhãn văn bản).
Trả về DUY NHẤT JSON: {"answer": "...", "claims": [{"block": "B#", "quote": "..."}], "insufficient": false}
- answer: ngắn gọn, tối đa 60 từ, đi thẳng vào ý được hỏi.
- claims: mỗi văn bản, mỗi Điều/Khoản mà answer dựa vào phải có ít nhất 1 claim riêng (kể cả Điều quy định hiệu lực/thời điểm áp dụng nếu answer nói về hiệu lực). quote = 5–25 từ chép NGUYÊN VĂN liên tục từ khối đó, không thêm "...".
- CHỈ đặt insufficient=true, claims=[] khi KHÔNG khối nào chứa quy định trả lời được câu hỏi: văn bản thuộc địa phương/cơ quan/đối tượng/thời kỳ khác với câu hỏi, hoặc không có quy định/số liệu được hỏi.
- Nếu ngữ cảnh chỉ trả lời được một phần (câu hỏi nhiều vế, có căn cứ cho một số vế) thì insufficient=false: trả lời các vế có căn cứ kèm claims, và nói ngắn vế nào văn bản trong ngữ cảnh chưa quy định. Không suy đoán ngoài ngữ cảnh.
"""
H.PROMPT_V3 = PROMPT_V6
CONFIGS["K1P"] = {"ret": {"PROMPT": "v3"}, "policy": "P2", "rescue": True}   # luna low + v6
CONFIGS["K1PS"] = {"ret": {"PROMPT": "v3"}, "policy": "P2", "rescue": True}  # gpt-6.2-sol low + v6
DEFAULT = dict(H.CFG)

def set_cfg(extra=None, nonce=0):
    H.CFG.clear(); H.CFG.update(DEFAULT); H.CFG.update(FROZEN_M2); H.CFG.update(extra or {}); H.CFG["NONCE"] = nonce
    GP.P.update({"S1_HARD": H.CFG["S1_HARD"], "S1_LOW": H.CFG["S1_LOW"]})

def _replace(a, b):  # D6/B: Windows may hold the file briefly (scanner) -> retry
    import time
    for i in range(10):
        try: return os.replace(a, b)
        except PermissionError: time.sleep(0.5 * (i + 1))
    os.replace(a, b)
QCACHE = os.path.join(HERE, "qemb_bge_final.npz"); _LOCK = threading.Lock(); _MEM = {}
_key = lambda q: hashlib.sha1(q.encode("utf-8")).hexdigest()
def qembed_bge(qs):
    with _LOCK:
        if not all(_key(q) in _MEM for q in qs):
            cache = {}
            if os.path.exists(QCACHE):
                with np.load(QCACHE) as z: cache = dict(z)
            todo = [q for q in dict.fromkeys(qs) if _key(q) not in cache]
            for q in todo:
                body = json.dumps({"model": "bge-m3", "input": [q], "truncate": True}).encode()
                r = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11434/api/embed", body, {"Content-Type": "application/json"}), timeout=120))
                cache[_key(q)] = np.array(r["embeddings"][0], dtype=np.float32)
            if todo:  # atomic: a crash mid-write must not corrupt the cache (13:50 incident)
                np.savez(QCACHE + ".tmp.npz", **cache); _replace(QCACHE + ".tmp.npz", QCACHE)
            _MEM.update({k: v / np.linalg.norm(v) for k, v in cache.items()})
    return {q: _MEM[_key(q)] for q in qs}
H.qembed = lambda sq: (qembed_bge(sq), None)

def world():
    set_cfg(); W = H.HWorld()
    M = np.load(r"C:\LegalRAG\data\index\bge-m3\vectors.npy"); assert M.shape[0] == len(W.texts); W.M = M
    W.dorder = {k: [n for n in t["nodes"] if n["kind"] == "dieu" and n["sub"] is None] for k, t in W.trees.items()}
    return W

def ctx(W, q, qv):
    H._A_Q = q  # A's select_docs reads the question from here
    return H.contexts(W, "M2", q, qv)

# ====================== A: retrieval functions, copied unchanged from experiments/D5/A/a_core.py (all flags default off) ======================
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

# ====================== B: generation, rescue (R), policy (P2), refs=expand ======================
def gen(q, blocks, W):
    p = H.gen_prompt(q, blocks)
    txt, sec, cached = llm.call(p, effort=H.CFG["GEN_EFFORT"])
    js = llm.parse_json(txt, True) or {"answer": txt, "claims": [], "insufficient": False}
    cites, bad = H.verify(js, blocks, W)
    return {"p": p, "txt": txt, "sec": sec, "cached": cached, "js": js, "cites": cites, "bad": bad}

def keep(g, policy):
    """True = answer shown. strict: no `insufficient`, >=1 verified cite. P2: `insufficient` kept only with >=2 verified cites."""
    if not g["cites"]: return False
    return not g["js"].get("insufficient") or (policy == "P2" and len(g["cites"]) >= 2)

def expand(W, q, sel2, blocks, queries, cap=9000):
    """per-query hybrid ranking: its top doc joins (<=5 docs, close to its s1), its top-2 Điều in selected docs appended"""
    V = qembed_bge(queries); used = 0; found = H.found_docs(W, q)
    have = {(E.norm_num(r["doc_number"]), r.get("article", "")) for r, _ in blocks}
    full = {E.norm_num(r["doc_number"]) for r, _ in blocks if r.get("path") == "toàn văn"}
    def add(ref, txt):
        nonlocal used
        if used + len(txt) > cap: return False
        blocks.append((ref, txt)); used += len(txt); return True
    for s in queries:
        u2, cbu2, db2, do2, _, s1b = H.rank(W, s, V[s], True, found or None)
        top = do2[0] if do2 else None
        if top and top not in sel2 and len(sel2) < 5 and db2.get(top, 0) >= s1b - GP.P["DELTA"]:
            sel2.append(top)
            if len(W.full[top]) <= H.CFG["SHORT2"]:
                if add(GP.ref(W, top, path="toàn văn"), W.full[top]): full.add(top)
            else: add(GP.ref(W, top, path="phần đầu"), W.header(top, H.CFG["HEADER_CAP"]))
        for u in [u for u in u2 if u[0] in sel2 and u[0] not in full][:2]:
            r = GP.unit_ref(W, u)
            if (u[0], r["article"]) in have: continue
            if add(r, GP.ranked_text(W.texts, cbu2.get(u, []) + [i for i in W.by_unit[u] if i not in cbu2.get(u, [])], H.CFG["UNIT_CAP"])):
                have.add((u[0], r["article"]))
    return used

def expand_refs(W, blocks, units):
    out = []
    for r, _ in blocks:
        if r.get("path") == "toàn văn":
            k = E.norm_num(r["doc_number"]); us = [GP.unit_ref(W, u) for u in units if u[0] == k]
            out += [dict(u, path="toàn văn") for u in us if u.get("article")] or [r]
        else: out.append(r)
    return [dict(t) for t in {json.dumps(x, sort_keys=True, ensure_ascii=False): x for x in out}.values()]

# ====================== D6: Jev gate S-J60 (state / questions copied unchanged from experiments/D6/A/a_jev.py) ======================
import re, time
sys.path.insert(0, r"C:\LegalRAG\experiments\D6\common")
JEV_CACHE, JEV_LEDGER, JEV_CAP = os.path.join(HERE, "jev_cache.json"), os.path.join(HERE, "jev_ledger.jsonl"), 0.012
JEV_CACHE_ONLY = False  # run_final.py --jev-cache-only: a cache miss is recorded as an error (= not flagged), never billed
_JEV = None
NGAY = re.compile(r"ngày\s+\d+\s+tháng\s+\d+\s+năm\s+\d{4}")
def jev_body(t, path):
    if path in ("toàn văn", "phần đầu"):
        m = NGAY.search(t[:600])
        if m: t = t[m.end():]
        t = t.split("Căn cứ")[0] if "Căn cứ" in t[:400] else t
    return t
def jev_state(q, blocks, head=160, maxb=12):
    lines = [f"CÂU HỎI: {q}", "", "NGỮ CẢNH LƯỢT 1 (chỉ phần đầu mỗi khối):"]
    for i, (r, t) in enumerate(blocks[:maxb]):
        doc, art, path = r["doc_number"], r.get("article", ""), r.get("path", "")
        lab = " ".join(x for x in (doc, art, path if path and path != art else "") if x)
        lines.append(f"[B{i}] {lab}: " + " ".join(jev_body(t, path)[:head].split()))
    return "\n".join(lines)
JEV_QV = {
    "suff_en": {"type": "noul", "instructions": "A legal QA system retrieved the context blocks listed in the state (only the first characters of each block are shown). Do these blocks come from the right legal documents and articles to fully answer every part of the question?"},
    "miss_en": {"type": "noul", "instructions": "Does answering the question require a legal document or topic that is NOT among the retrieved context blocks (e.g. the question asks about a second law, a different subject, or something the listed documents do not regulate)?"},
    "cov_en": {"type": "score", "instructions": "How well do the retrieved context blocks cover what the question asks?",
               "criteria": ["unrelated: the blocks are about a different subject", "partial: some parts of the question are covered, others are not", "full: the blocks address every part of the question"]},
}
def _jev_replace_retry():  # Windows AV may lock the fresh cache file for a moment (WinError 5): retry, never lose a paid answer
    rep = os.replace
    def r(a, b):
        for k in range(10):
            try: return rep(a, b)
            except PermissionError: time.sleep(0.3 * (k + 1))
        return rep(a, b)
    return r
def jev_gate(q, blocks, J):
    """-> {jev_miss_en, jev_lat_s, jev_tok, jev_cached, jev_error}; any error/refusal/timeout = not flagged (K1 path)"""
    global _JEV
    from jev import Jev
    if _JEV is None:
        os.replace = _jev_replace_retry(); _JEV = Jev(cache=JEV_CACHE, ledger=JEV_LEDGER, cap_usd=JEV_CAP, model=J["model"])
    st = jev_state(q, blocks, J["head"], J["maxb"]); qs = {k: JEV_QV[k] for k in J["keys"]}
    if JEV_CACHE_ONLY:
        key = hashlib.sha256(json.dumps({"model": J["model"], "state": st, "questions": qs}, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        if key not in _JEV.cache: return {"jev_miss_en": None, "jev_lat_s": None, "jev_tok": None, "jev_cached": False, "jev_error": "cache miss (--jev-cache-only)"}
    try:
        o = _JEV.decide(st, qs)
    except Exception as e:
        return {"jev_miss_en": None, "jev_lat_s": None, "jev_tok": None, "jev_cached": False, "jev_error": repr(e)[:200]}
    a = o.get("answers", {}).get(J["flag"], {}); lat = o.get("_latency_s")
    p = a.get("noul") if a.get("type") == "noul" else None
    err = None if p is not None else "refusal/missing"
    if lat is not None and lat > J["timeout_s"]: err = f"timeout > {J['timeout_s']} s"
    return {"jev_miss_en": p, "jev_lat_s": lat, "jev_tok": o.get("usage", {}).get("input_tokens"), "jev_cached": o["_cached"], "jev_error": err}

def p2_context(W, x, K, Q, nonce):
    set_cfg(dict(K["ret"], TOP1=20, TOPN=5), nonce); c = ctx(W, x["question"], Q[x["question"]]); set_cfg(K["ret"], nonce)
    b = list(c["blocks"]); expand(W, x["question"], list(c["sel"]), b, H.subquestions(x["question"]) or [x["question"]])
    return b, c["units"]

def run_set(W, qs, name, nonce, threads=3):
    """-> list of records (same schema as experiments/H runs + pass2 fields). Contexts serial (H.CFG is global), LLM threaded."""
    from concurrent.futures import ThreadPoolExecutor
    K = CONFIGS[name]; Q = qembed_bge([x["question"] for x in qs]); set_cfg(K["ret"], nonce)
    P1 = {}
    for x in qs:
        c = ctx(W, x["question"], Q[x["question"]])
        P1[x["id"]] = (c, list(c["blocks"]), GP.gate(W, x["question"], c["sel"], c["s1"]))
    recs = {x["id"]: {"id": x["id"], "method": name, "calls": [], "answer": "", "cited_refs": [], "abstain": bool(P1[x["id"]][2]),
                      "abstain_reason": P1[x["id"]][2], "s1": round(P1[x["id"]][0]["s1"], 4), "pass2": False,
                      "t_det_ms": round(P1[x["id"]][0]["t_det"] * 1000, 1),
                      "retrieved_refs": expand_refs(W, P1[x["id"]][1], P1[x["id"]][0]["units"])} for x in qs}
    todo = [x for x in qs if not P1[x["id"]][2]]
    with ThreadPoolExecutor(threads) as ex: G1 = dict(zip([x["id"] for x in todo], ex.map(lambda x: gen(x["question"], P1[x["id"]][1], W), todo)))
    trig = [x for x in todo if K["rescue"] and (K.get("force") or G1[x["id"]]["js"].get("insufficient") or not G1[x["id"]]["cites"])]
    P2 = {}
    for x in trig:  # pass-2 contexts, serial
        b, units = p2_context(W, x, K, Q, nonce)
        if H.gen_prompt(x["question"], b) != H.gen_prompt(x["question"], P1[x["id"]][1]): P2[x["id"]] = (b, units)
    set_cfg(K["ret"], nonce)
    with ThreadPoolExecutor(threads) as ex: G2 = dict(zip(list(P2), ex.map(lambda i: gen(next(x["question"] for x in trig if x["id"] == i), P2[i][0], W), list(P2))))
    for x in todo:
        i = x["id"]; r = recs[i]; g = G1[i]; blocks, units = P1[i][1], P1[i][0]["units"]
        r["calls"].append({"kind": "gen", "in_chars": len(g["p"]), "out_chars": len(g["txt"]), "luna_s": round(g["sec"], 1), "cached": g["cached"]})
        if i in G2:
            g2 = G2[i]; r["calls"].append({"kind": "gen2", "in_chars": len(g2["p"]), "out_chars": len(g2["txt"]), "luna_s": round(g2["sec"], 1), "cached": g2["cached"]})
            r["pass2"] = True; r["pass1_answer"] = g["js"].get("answer", "")
            if keep(g2, K["policy"]) or not keep(g, K["policy"]): g, (blocks, units) = g2, P2[i]
        ok = keep(g, K["policy"])
        r.update({"answer": g["js"].get("answer", ""), "cited_refs": g["cites"] if ok else [], "bad_claims": g["bad"],
                  "insufficient": bool(g["js"].get("insufficient")), "abstain": not ok,
                  "abstain_reason": "" if ok else "llm insufficient / no verified quote (P2)" if K["policy"] == "P2" else "llm insufficient / no verified quote",
                  "retrieved_refs": expand_refs(W, blocks, units)})
    if K.get("jev"):  # S-J60: answers above are K1's; add the gate's decision + what a wasted speculative pass 2 would have read
        J = K["jev"]
        with ThreadPoolExecutor(4) as ex: JG = dict(zip([x["id"] for x in todo], ex.map(lambda x: jev_gate(x["question"], P1[x["id"]][1], J), todo)))
        for x in todo:
            i = x["id"]; r = recs[i]; g = JG[i]; r.update(g)
            fl = g["jev_error"] is None and g["jev_miss_en"] is not None and g["jev_miss_en"] >= J["tau"]
            p2_in = None
            if fl:
                if i in P2: p2_in = len(H.gen_prompt(x["question"], P2[i][0]))
                else:
                    b, _ = p2_context(W, x, K, Q, nonce); pr2 = H.gen_prompt(x["question"], b)
                    if pr2 != H.gen_prompt(x["question"], P1[i][1]): p2_in = len(pr2)
            r["spec"] = bool(fl and p2_in is not None); r["spec_p2_in_chars"] = p2_in if r["spec"] else None
        set_cfg(K["ret"], nonce)
    return [recs[x["id"]] for x in qs]
