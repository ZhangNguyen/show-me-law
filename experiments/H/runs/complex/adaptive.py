"""M2-AD: M2-A-final + an LLM-driven second retrieval only when the first answer says context is missing.
Pass 1 = frozen M2-A-final context, prompt v2 + a `need` field (<= 2 short legal-vocabulary queries for what is missing).
If need is non-empty (or insufficient / no verified quote): each need query gets a hybrid ranking (bge-m3); its top doc
joins (if close to that query's s1) and its top-2 Điều in selected docs are appended (<= 9000 extra chars), then pass 2 =
plain prompt v2 on the bigger context. Embedding bge-m3 via Ollama. LLM = gpt-6-luna via codex (0 USD).
Usage: adaptive.py <set> <tag> [--base]   (--base = frozen M2-A-final with bge-m3, no `need`, for the paired comparison)"""
import os, sys, json, re, hashlib, threading, urllib.request, time
import numpy as np
from concurrent.futures import ThreadPoolExecutor
H_DIR = r"C:\LegalRAG\experiments\H"
sys.path.insert(0, os.path.join(H_DIR, "vendor")); sys.path.insert(0, H_DIR)
import h_core as H
H.SETS["holdout4"] = ["holdout4_blind.jsonl"]
SET, TAG, BASE_ONLY = sys.argv[1], sys.argv[2], "--base" in sys.argv
assert not (SET == "holdout4" and TAG.startswith("dev")), "tag naming guard"
FROZEN = json.load(open(os.path.join(H_DIR, "runs", "FROZEN_d4.json"), encoding="utf-8"))["configs"]["M2-A-final"]["cfg"]
H.CFG.update(FROZEN); H.CFG["NONCE"] = int("--s1" in sys.argv); H.GP.P.update({"S1_HARD": H.CFG["S1_HARD"], "S1_LOW": H.CFG["S1_LOW"]})
QCACHE = r"C:\LegalRAG\experiments\H\runs\emb_k20\qemb_bge.npz"; LOCK = threading.Lock()
key = lambda q: hashlib.sha1(q.encode("utf-8")).hexdigest()

def qembed_bge(qs):
    with LOCK:  # the npz cache is rewritten whole: serialise (the debate-4 race)
        cache = dict(np.load(QCACHE)) if os.path.exists(QCACHE) else {}
        todo = [q for q in dict.fromkeys(qs) if key(q) not in cache]
        for q in todo:
            body = json.dumps({"model": "bge-m3", "input": [q], "truncate": True}).encode()
            r = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11434/api/embed", body, {"Content-Type": "application/json"}), timeout=120))
            cache[key(q)] = np.array(r["embeddings"][0], dtype=np.float32)
        if todo: np.savez(QCACHE, **cache)
    return {q: cache[key(q)] / np.linalg.norm(cache[key(q)]) for q in qs}

NEED = ('\n- Thêm trường "need": nếu ngữ cảnh THIẾU một phần cần để trả lời đủ (Điều/Khoản được dẫn chiếu, văn bản khác, quy định chi tiết, '
        'số liệu) thì ghi tối đa 2 truy vấn tìm kiếm ngắn, dùng thuật ngữ pháp lý như trong văn bản luật; nếu đã đủ thì "need": [].\n')

def gen(q, blocks, need):
    p = H.gen_prompt(q, blocks)
    if need: p = p.replace('"insufficient": false}', '"insufficient": false, "need": []}', 1).replace("\nKhông dùng công cụ.", NEED + "Không dùng công cụ.", 1)
    txt, sec, _ = H.llm.call(p, effort=H.CFG["GEN_EFFORT"])
    js = H.llm.parse_json(txt, True) or {"answer": txt, "claims": [], "insufficient": False}
    return p, txt, sec, js

def expand(W, q, sel2, blocks, queries, cap=9000):
    """second retrieval for the LLM's `need` queries (same mechanics as h_core.subq_expand, without the >=2-parts guard)"""
    V = qembed_bge(queries); used = 0; found = H.found_docs(W, q)
    have = {(H.E.norm_num(r["doc_number"]), r.get("article", "")) for r, _ in blocks}
    full = {H.E.norm_num(r["doc_number"]) for r, _ in blocks if r.get("path") == "toàn văn"}
    def add(ref, txt):
        nonlocal used
        if used + len(txt) > cap: return False
        blocks.append((ref, txt)); used += len(txt); return True
    for s in queries:
        u2, cbu2, db2, do2, _, s1b = H.rank(W, s, V[s], True, found or None)
        top = do2[0] if do2 else None
        if top and top not in sel2 and len(sel2) < 5 and db2.get(top, 0) >= s1b - H.GP.P["DELTA"]:
            sel2.append(top)
            if len(W.full[top]) <= H.CFG["SHORT2"]:
                if add(H.GP.ref(W, top, path="toàn văn"), W.full[top]): full.add(top)
            else: add(H.GP.ref(W, top, path="phần đầu"), W.header(top, H.CFG["HEADER_CAP"]))
        for u in [u for u in u2 if u[0] in sel2 and u[0] not in full][:2]:
            r = H.GP.unit_ref(W, u)
            if (u[0], r["article"]) in have: continue
            if add(r, H.GP.ranked_text(W.texts, cbu2.get(u, []) + [i for i in W.by_unit[u] if i not in cbu2.get(u, [])], H.CFG["UNIT_CAP"])):
                have.add((u[0], r["article"]))
    return used

def run(W, x, qv):
    q = x["question"]; c = H.contexts(W, "M2", q, qv); blocks = c["blocks"]
    reason = H.GP.gate(W, q, c["sel"], c["s1"])
    rec = {"id": x["id"], "method": "M2-AD" if not BASE_ONLY else "M2", "calls": [], "answer": "", "cited_refs": [], "abstain": bool(reason),
           "abstain_reason": reason, "s1": round(c["s1"], 4), "support_refs": H.GP.support_refs(W, c["sel"] or []),
           "retrieved_refs": [r for r, _ in blocks], "pass2": False}
    if reason: return rec
    p, txt, sec, js = gen(q, blocks, need=not BASE_ONLY)
    rec["calls"].append({"kind": "gen", "in_chars": len(p), "out_chars": len(txt), "luna_s": round(sec, 1)})
    cites, bad = H.verify(js, blocks, W)
    need = [str(n).strip() for n in (js.get("need") or []) if str(n).strip()][:2] if not BASE_ONLY else []
    rec["need"] = need; rec["ctx_blocks_pass1"] = [r for r, _ in blocks]
    if not BASE_ONLY and (need or js.get("insufficient") or not cites):
        extra = expand(W, q, list(c["sel"]), blocks, need or [q])
        if extra:
            rec["pass2"] = True; rec["pass2_chars"] = extra
            p, txt, sec, js = gen(q, blocks, need=False)
            rec["calls"].append({"kind": "gen2", "in_chars": len(p), "out_chars": len(txt), "luna_s": round(sec, 1)})
            cites, bad = H.verify(js, blocks, W)
    rec.update({"answer": js.get("answer", ""), "cited_refs": cites, "bad_claims": bad, "insufficient": bool(js.get("insufficient")),
                "retrieved_refs": [r for r, _ in blocks], "ctx_text": H.T.flat("\n".join(t for _, t in blocks))})
    if js.get("insufficient") or not cites:
        rec.update({"abstain": True, "abstain_reason": "llm insufficient / no verified quote", "cited_refs": []})
    return rec

if __name__ == "__main__":
    W = H.HWorld(); M = np.load(r"C:\LegalRAG\data\index\bge-m3\vectors.npy"); assert M.shape[0] == len(W.texts); W.M = M
    qs = H.load_set(SET); Q = qembed_bge([x["question"] for x in qs])
    def job(x):
        try: return run(W, x, Q[x["question"]])
        except Exception as e: return {"id": x["id"], "error": str(e)[:300], "cited_refs": [], "retrieved_refs": [], "abstain": True, "calls": []}
    t0 = time.time()
    with ThreadPoolExecutor(4) as ex: res = list(ex.map(job, qs))
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"{TAG}_{SET}.jsonl")
    with open(out, "w", encoding="utf-8") as f:
        for r in res: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(json.dumps({"out": out, "n": len(res), "errors": sum("error" in r for r in res), "pass2": sum(r.get("pass2", False) for r in res),
                      "abstain": sum(r["abstain"] for r in res), "min": round((time.time() - t0) / 60, 1)}))
