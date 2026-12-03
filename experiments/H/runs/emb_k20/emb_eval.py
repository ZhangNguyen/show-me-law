"""Compare embeddings (qwen3-0.6b, bge-m3, qwen3-8b) at k up to 20. 0 LLM, 0 OpenRouter.
(a) dense-only excerpt recall@k: do the top-k Điều (dense ranking) contain every gold excerpt segment?
(b) M2-A-final pipeline context sufficiency at base K and K20, + prompt tokens."""
import os, sys, json, re, hashlib, statistics, urllib.request
import numpy as np
H_DIR = r"C:\LegalRAG\experiments\H"
sys.path.insert(0, os.path.join(H_DIR, "vendor")); sys.path.insert(0, H_DIR)
import h_core as H

OUT = sys.argv[1]; SCR = os.path.dirname(OUT)
DEFAULT = dict(H.CFG)
BASE = json.load(open(os.path.join(H_DIR, "runs", "FROZEN_d4.json"), encoding="utf-8"))["configs"]["M2-A-final"]["cfg"]
KS = (1, 5, 10, 20)
key = lambda q: hashlib.sha1(q.encode("utf-8")).hexdigest()

def segments(x):
    out = []
    for part in str(x.get("source_excerpt") or "").split(" | "):
        out += [s.strip(" .;,") for s in re.split(r"\s*(?:\.\.\.|…)\s*", part)]
    return [s for s in out if len(s) >= 8]

def set_cfg(extra):
    H.CFG.clear(); H.CFG.update(DEFAULT); H.CFG.update(BASE); H.CFG.update(extra)
    H.GP.P.update({"S1_HARD": H.CFG["S1_HARD"], "S1_LOW": H.CFG["S1_LOW"]})

LOCAL = {"bge": ("bge-m3", r"C:\LegalRAG\experiments\G\emb_bge-m3.npy", None),
         # API 8b corpus + local Ollama 8b queries (cos local vs API: query 0.986, corpus 0.989); cut to 1024 like the API run
         "8bM": ("qwen3-embedding:8b", r"C:\LegalRAG\experiments\C\emb_qwen3_8b.npy", 1024)}

def qembed_oll(emb, qs):
    model, _, cut = LOCAL[emb]
    path = os.path.join(SCR, "qemb_bge.npz" if emb == "bge" else "qemb_qwen3-embedding_8b.npz"); cache = dict(np.load(path)) if os.path.exists(path) else {}
    todo = [q for q in dict.fromkeys(qs) if key(q) not in cache]
    for q in todo:
        body = json.dumps({"model": model, "input": [q], "truncate": True}).encode()
        r = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11434/api/embed", body, {"Content-Type": "application/json"}), timeout=120))
        cache[key(q)] = np.array(r["embeddings"][0], dtype=np.float32)
    if todo: np.savez(path, **cache)
    out = {}
    for q in qs:
        v = cache[key(q)][:cut] if cut else cache[key(q)]; out[q] = v / np.linalg.norm(v)
    return out

def qembed(emb, qs):
    if emb in LOCAL: return qembed_oll(emb, qs)
    if emb == "8b":  # cached only: refuse anything that would call OpenRouter
        c = np.load(H.QCACHE8); assert all(key(q) in c.files for q in qs), "8b query not cached"
    return H.qembed(qs)[0]

def world(emb):
    set_cfg({"EMB": emb if emb not in LOCAL else "8b"})  # local models: start from 8b world, swap matrix below
    W = H.HWorld()
    if emb in LOCAL:
        _, path, cut = LOCAL[emb]; M = np.load(path); assert len(M) == len(W.texts)
        M = M[:, :cut] if cut else M; W.M = M / np.linalg.norm(M, axis=1, keepdims=True)
    return W

res = {}
res["cos_local_vs_api"] = {"query_mean": 0.9864, "query_min": 0.9704, "corpus_first64_mean": 0.9893}
for emb in ("06b", "bge", "8b", "8bM"):
    W = world(emb)
    for set_name in ("dev4", "holdout3"):
        if emb == "8b" and set_name == "holdout3": continue
        qs = [x for x in H.load_set(set_name) if x["expected_context_refs"] and segments(x)]
        set_cfg({"EMB": "06b" if emb in LOCAL else emb})  # EMB only steers H.qembed; local models bypass it
        Q = qembed(emb, [x["question"] for x in qs])
        rec = {k: [] for k in KS}; pipe = {"base": ([], []), "K20": ([], [])}
        for x in qs:
            segs = [H.T.flat(s) for s in segments(x)]; qv = Q[x["question"]]
            units = H.rank(W, x["question"], qv, hybrid=False)[0]
            for k in KS:
                txt = H.T.flat("\n".join(W.texts[i] for u in units[:k] for i in W.by_unit[u]))
                rec[k].append(all(s in txt for s in segs))
            for name, extra in (("base", {}), ("K20", {"TOP1": 20, "TOPN": 5})):
                set_cfg({**extra, "EMB": "06b" if emb in LOCAL else emb})
                c = H.contexts(W, "M2", x["question"], qv); ctx = H.T.flat("\n".join(t for _, t in c["blocks"]))
                pipe[name][0].append(all(s in ctx for s in segs)); pipe[name][1].append(len(H.gen_prompt(x["question"], c["blocks"])) / 3)
        n = len(qs)
        r = {f"recall@{k}": f"{sum(v)}/{n}" for k, v in rec.items()}
        for name, (ok, tok) in pipe.items(): r[f"pipe_{name}"] = f"{sum(ok)}/{n} tok~{round(statistics.mean(tok))}"
        res[f"{emb} | {set_name}"] = r; print(emb, set_name, r, flush=True)
json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
