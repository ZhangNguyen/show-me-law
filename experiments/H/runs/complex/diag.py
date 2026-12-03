"""Complex / multi-retrieval / paraphrase diagnostics. 0 LLM, 0 OpenRouter. Embedding = bge-m3 (production choice), Ollama.
Per question: cheap signals (known before the LLM call), gold depth in dense and BM25 Điều rankings, lexical overlap,
and context sufficiency for base / K20 / SUBQ / K20+SUBQ.  Usage: diag.py <set> <out.json>"""
import os, sys, json, re, hashlib, urllib.request
import numpy as np
H_DIR = r"C:\LegalRAG\experiments\H"
sys.path.insert(0, os.path.join(H_DIR, "vendor")); sys.path.insert(0, H_DIR)
import h_core as H

SET, OUT = sys.argv[1], sys.argv[2]
H.SETS["holdout4"] = ["holdout4_blind.jsonl"]
DEFAULT = dict(H.CFG)
BASE = json.load(open(os.path.join(H_DIR, "runs", "FROZEN_d4.json"), encoding="utf-8"))["configs"]["M2-A-final"]["cfg"]
VARIANTS = {"base": {}, "K20": {"TOP1": 20, "TOPN": 5}, "SUBQ": {"SUBQ": True}, "K20+SUBQ": {"TOP1": 20, "TOPN": 5, "SUBQ": True}}
QCACHE = r"C:\LegalRAG\experiments\H\runs\emb_k20\qemb_bge.npz"
key = lambda q: hashlib.sha1(q.encode("utf-8")).hexdigest()

def set_cfg(extra):
    H.CFG.clear(); H.CFG.update(DEFAULT); H.CFG.update(BASE); H.CFG.update(extra)
    H.GP.P.update({"S1_HARD": H.CFG["S1_HARD"], "S1_LOW": H.CFG["S1_LOW"]})

def qembed_bge(qs):  # single-threaded on purpose (the npz cache is not safe for concurrent writers)
    cache = dict(np.load(QCACHE)) if os.path.exists(QCACHE) else {}
    todo = [q for q in dict.fromkeys(qs) if key(q) not in cache]
    for q in todo:
        body = json.dumps({"model": "bge-m3", "input": [q], "truncate": True}).encode()
        r = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11434/api/embed", body, {"Content-Type": "application/json"}), timeout=120))
        cache[key(q)] = np.array(r["embeddings"][0], dtype=np.float32)
    if todo: np.savez(QCACHE, **cache)
    return {q: cache[key(q)] / np.linalg.norm(cache[key(q)]) for q in qs}

def segments(x):
    out = []
    for part in str(x.get("source_excerpt") or "").split(" | "):
        out += [s.strip(" .;,") for s in re.split(r"\s*(?:\.\.\.|…)\s*", part)]
    return [s for s in out if len(s) >= 8]

STOP = set("của và các là có được cho với theo trong không thì này đó những một khi về để người tôi mình bao nhiêu gì nào ai ở hay hoặc phải".split())
toks = lambda s: {t for t in re.findall(r"\w+", s.lower()) if t not in STOP and not t.isdigit()}
MARK = re.compile(r"\b(đồng thời|ngoài ra|so sánh|khác nhau|giống nhau|cả hai|lần lượt|bên cạnh|trường hợp|nếu|thì|sau đó|kèm theo)\b", re.I)

def unit_depth(W, units, segs):
    """deepest rank (1-based) needed so that the first `rank` Điều contain every gold segment; 999 if not within 200"""
    worst = 0
    for s in segs:
        r = next((j + 1 for j, u in enumerate(units[:200]) if s in H.T.flat("\n".join(W.texts[i] for i in W.by_unit[u]))), 999)
        worst = max(worst, r)
    return worst

set_cfg({"EMB": "06b"}); W = H.HWorld()
M = np.load(r"C:\LegalRAG\data\index\bge-m3\vectors.npy"); assert M.shape[0] == len(W.texts); W.M = M
qs = H.load_set(SET); Q = qembed_bge([x["question"] for x in qs])
H.qembed = lambda sq: (qembed_bge(sq), None)  # SUBQ embeds sub-questions through H.qembed: route it to bge-m3 too
rows = []
for x in qs:
    q = x["question"]; qv = Q[q]; segs = [H.T.flat(s) for s in segments(x)]
    set_cfg({}); units, cbu, docbest, docorder, bmr, s1 = H.rank(W, q, qv, True)
    ds = sorted(docbest.values(), reverse=True) + [0, 0]
    sims = W.M @ qv; ubest = []
    for u in units[:5]: ubest.append(max(float(sims[i]) for i in cbu[u]))
    bm_units = []
    for i, _ in W.idx.search(q, 3000):
        u = H.X.unit(W.idx.meta[i])
        if u not in bm_units: bm_units.append(u)
    gold_txt = " ".join(segs)
    r = {"id": x["id"], "cat": x.get("category", ""), "answerable": bool(x["expected_context_refs"]) and bool(segs),
         "n_gold_docs": len({ref.get("doc_number") for ref in x["expected_context_refs"]}),
         "n_gold_refs": len(x["expected_context_refs"]),
         "sig": {"nsub": len(H.subquestions(q)), "s1": round(s1, 4), "gap12": round(ds[0] - ds[1], 4),
                 "nclose": sum(v >= s1 - H.GP.P["DELTA"] for v in docbest.values()),
                 "agree": int(bool(bmr) and docorder[0] == min(bmr, key=bmr.get)), "umargin": round(ubest[0] - ubest[-1], 4),
                 "qlen": len(q.split()), "marks": len(MARK.findall(q))}}
    if r["answerable"]:
        r["depth_dense"] = unit_depth(W, units, segs); r["depth_bm25"] = unit_depth(W, bm_units, segs)
        qt = toks(q); r["overlap"] = round(len(qt & toks(gold_txt)) / max(1, len(qt)), 3)
    for name, extra in VARIANTS.items():
        set_cfg(extra); c = H.contexts(W, "M2", q, qv); ctx = H.T.flat("\n".join(t for _, t in c["blocks"]))
        r[name] = {"suff": bool(segs) and all(s in ctx for s in segs), "tok": round(len(H.gen_prompt(q, c["blocks"])) / 3), "nsel": len(c["sel"])}
    rows.append(r)
json.dump(rows, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
ans = [r for r in rows if r["answerable"]]
print(SET, len(rows), {v: f"{sum(r[v]['suff'] for r in ans)}/{len(ans)} tok~{round(np.mean([r[v]['tok'] for r in ans]))}" for v in VARIANTS})
