r"""Agent F shared helpers: C's Điều-level index (copied, read-only cache), question embeddings cache, dev/holdout split.
Run with system python (numpy only):  python C:\AI\LegalRAG\experiments\F\common.py   (builds qemb cache + split)
"""
import os, sys, json, re, hashlib, unicodedata
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "c_copy"))
import exp1_bm25 as E, exp2_hybrid as H, exp3_v2 as X  # noqa: E402

EVAL = r"C:\AI\LegalRAG\data\eval"
SETS = {"v2": os.path.join(EVAL, "legal_benchmark_v2.jsonl"), "cx": os.path.join(EVAL, "legal_benchmark_complex.jsonl")}
QEMB = os.path.join(HERE, "qemb.npz")

def norm(s): return re.sub(r"\s+", " ", unicodedata.normalize("NFC", (s or "").replace("\xa0", " "))).strip()
def load(name): return [json.loads(l) for l in open(SETS[name], encoding="utf-8") if l.strip()]

def split_of(q):
    """Deterministic, stratified by category: rank ids by sha1 within category, even rank -> dev, odd -> holdout."""
    return SPLIT.get(q["id"], "dev")

def _make_split():
    out = {}
    for name in SETS:
        by = {}
        for q in load(name): by.setdefault(q.get("category", ""), []).append(q["id"])
        for ids in by.values():
            for r, i in enumerate(sorted(ids, key=lambda i: hashlib.sha1(i.encode()).hexdigest())):
                out[i] = "dev" if r % 2 == 0 else "holdout"
    return out
SPLIT = _make_split()

def qemb():
    """id -> unit vector (qwen3-embedding-8b, same model as C's corpus cache). Cached; only missing ids are embedded."""
    cache = dict(np.load(QEMB)) if os.path.exists(QEMB) else {}
    todo = [q for n in SETS for q in load(n) if q["id"] not in cache]
    for i in range(0, len(todo), 32):
        V = H.embed([q["question"] for q in todo[i:i + 32]])
        cache.update({q["id"]: v for q, v in zip(todo[i:i + 32], V)})
    if todo:
        np.savez(QEMB, **cache); print("embedded", len(todo), "questions, cost_usd", H.COST["embed"])
    return cache

if __name__ == "__main__":
    c = qemb(); print(len(c), "cached")
    from collections import Counter
    print(Counter((k[:2], v) for k, v in SPLIT.items()))
