# D5/A/k2: copy of experiments/D5/B (round 2) run unchanged except: A3 retrieval option (acore.A3, r2 --ret A3); own caches in D5/A/k2.
"""D5/B shared setup. Reuses experiments/H (read-only) with OWN llm cache (D5/B/llm.py) and OWN bge-m3 query cache.
dev5 = dev4 + holdout3 + holdout4. Import this before anything from H / H2."""
import os, sys, json, hashlib, threading, urllib.request
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import llm  # noqa: E402  own copy -> sys.modules["llm"], so h_core / H2 judge use OUR cache, never H's or H2's
H_DIR = r"C:\LegalRAG\experiments\H"; H2_DIR = r"C:\LegalRAG\experiments\H2"
sys.path.insert(0, os.path.join(H_DIR, "vendor")); sys.path.insert(0, H_DIR)
import h_core as H  # noqa: E402
assert H.llm is llm
sys.path.append(H2_DIR); sys.path.append(r"C:\LegalRAG\scripts\eval")
H.SETS["holdout4"] = ["holdout4_blind.jsonl"]
H.SETS["dev5"] = H.SETS["dev4"] + ["holdout3_blind.jsonl", "holdout4_blind.jsonl"]
SUBSETS = ("dev4", "holdout3", "holdout4")
FROZEN = json.load(open(os.path.join(H_DIR, "runs", "FROZEN_d4.json"), encoding="utf-8"))["configs"]["M2-A-final"]["cfg"]
DEFAULT = dict(H.CFG)
RUNS = os.path.join(HERE, "runs"); os.makedirs(RUNS, exist_ok=True)

def set_cfg(extra=None, nonce=0):
    H.CFG.clear(); H.CFG.update(DEFAULT); H.CFG.update(FROZEN); H.CFG.update(extra or {}); H.CFG["NONCE"] = nonce
    H.GP.P.update({"S1_HARD": H.CFG["S1_HARD"], "S1_LOW": H.CFG["S1_LOW"]})

QCACHE = os.path.join(HERE, "qemb_bge_B.npz"); LOCK = threading.Lock()
key = lambda q: hashlib.sha1(q.encode("utf-8")).hexdigest()

def qembed_bge(qs):
    with LOCK:  # npz is rewritten whole: one writer at a time
        cache = {}
        if os.path.exists(QCACHE):
            with np.load(QCACHE) as z: cache = dict(z)  # D5/A: close handle (Windows rewrite failed once)
        todo = [q for q in dict.fromkeys(qs) if key(q) not in cache]
        for q in todo:
            body = json.dumps({"model": "bge-m3", "input": [q], "truncate": True}).encode()
            r = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11434/api/embed", body, {"Content-Type": "application/json"}), timeout=120))
            cache[key(q)] = np.array(r["embeddings"][0], dtype=np.float32)
        if todo: np.savez(QCACHE + ".tmp.npz", **cache); os.replace(QCACHE + ".tmp.npz", QCACHE)  # D5/A: atomic
    return {q: cache[key(q)] / np.linalg.norm(cache[key(q)]) for q in qs}

H.qembed = lambda sq: (qembed_bge(sq), None)  # SUBQ path embeds through H.qembed: route to bge-m3 + our cache

def world():
    set_cfg(); W = H.HWorld()
    M = np.load(r"C:\LegalRAG\data\index\bge-m3\vectors.npy"); assert M.shape[0] == len(W.texts); W.M = M
    return W

def segs(x):
    import re
    out = []
    for part in str(x.get("source_excerpt") or "").split(" | "):
        out += [s.strip(" .;,") for s in re.split(r"\s*(?:\.\.\.|…)\s*", part)]
    return [H.T.flat(s) for s in out if len(s) >= 8]

def suff(x, blocks):
    ctx = H.T.flat("\n".join(t for _, t in blocks)); sg = segs(x)
    return bool(sg) and all(s in ctx for s in sg)
