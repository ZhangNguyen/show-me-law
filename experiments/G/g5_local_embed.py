r"""Agent G round 2, exp G5 (0 LLM, 0 USD): can an embedding model that also runs on Workers AI replace
qwen3-embedding-8b@1024?  Candidates run LOCALLY via Ollama (weights from the Ollama registry, not Hugging Face):
bge-m3 (Workers AI: @cf/baai/bge-m3) and qwen3-embedding:0.6b (Workers AI: @cf/qwen/qwen3-embedding-0.6b).
Same corpus chunks as C's cache (2060 chunks, text[:6000]), same 95 answerable + 4 unanswerable questions.
Metrics: recall@5/@10 (doc, Điều) of gold units; context sufficiency of F's P0/P5 policy (imported read-only) when its
dense index is swapped; s1 (top cosine) gap answerable vs unanswerable.  Corpus embeddings cached in G/emb_<model>.npy.
Local CPU latency is NOT Workers AI latency.
Run: set PYTHONDONTWRITEBYTECODE=1 & C:\AI\LegalRAG\experiments\C\.venv\Scripts\python.exe C:\AI\LegalRAG\experiments\G\g5_local_embed.py
"""
import os, sys, json, time, urllib.request
import numpy as np
import common as G, g1_context as X
from g4_headtohead import F2, T

QI = "Instruct: Given a question about Vietnamese law, retrieve the legal provision that answers it\nQuery: "

def oll(model, texts):
    body = json.dumps({"model": model, "input": texts, "truncate": True, "options": {"num_ctx": 8192}}).encode()
    r = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11434/api/embed", body, {"Content-Type": "application/json"}), timeout=600))
    v = np.array(r["embeddings"], dtype=np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)

def corpus(model, texts):
    p = os.path.join(G.HERE, f"emb_{model.replace(':', '_').replace('/', '_')}.npy")
    if os.path.exists(p): return np.load(p), None
    t0 = time.perf_counter(); M = np.vstack([oll(model, texts[i:i + 16]) for i in range(0, len(texts), 16)])
    np.save(p, M); return M, time.perf_counter() - t0

def evaluate(c, W, M, Qd, qs):
    W.M = M; rec5 = []; rec10 = []; suff = {"P0": 0, "P5": 0}; tok = []; s1p = []; s1n = []
    for q in qs:
        qv = Qd[q["id"]]; sims = M @ qv
        if not q["expected_context_refs"]: s1n.append(float(sims.max())); continue
        s1p.append(float(sims.max()))
        allow = ({G.norm_num(m.group(0)) for m in G.NUM_RE.finditer(q["question"])} & c.keyset) or None
        units = X.unit_rank(c, sims, allow)[0]; gu = X.gold_units(c, q)
        if gu:
            rec5.append(sum(u in units[:5] for u in gu) / len(gu)); rec10.append(sum(u in units[:10] for u in gu) / len(gu))
        ctx, _ = F2.contexts(W, q["question"], qv, F2.DEFAULT)
        segs = [T.flat(s) for s in q["source_excerpt"].split(" | ") if s.strip()]
        for k in suff: suff[k] += all(s in T.flat(ctx[k]) for s in segs)
        tok.append(len(ctx["P5"]) / 3)
    n = len(s1p)
    return {"recall@5_unit": round(float(np.mean(rec5)), 3), "recall@10_unit": round(float(np.mean(rec10)), 3),
            "P0_all_in": f'{suff["P0"]}/{n}', "P5_all_in": f'{suff["P5"]}/{n}', "P5_tok_mean": int(np.mean(tok)),
            "s1_answerable_p5_p50": [round(float(np.percentile(s1p, p)), 3) for p in (5, 50)], "s1_unanswerable": [round(x, 3) for x in s1n]}

def main():
    c = G.Corpus(); W = F2.World()
    v2, cx = G.load(G.V2), G.load(G.CX); qs = cx + v2
    Q8 = dict(zip([q["id"] for q in v2], G.qemb("v2", [q["question"] for q in v2]))); Q8.update(zip([q["id"] for q in cx], G.qemb("cx", [q["question"] for q in cx])))
    out = {}
    M8 = c.M[:, :1024] / np.linalg.norm(c.M[:, :1024], axis=1, keepdims=True)
    Q8d = {k: v[:1024] / np.linalg.norm(v[:1024]) for k, v in Q8.items()}
    out["qwen3-8b@1024 (OpenRouter)"] = evaluate(c, W, M8, Q8d, qs)
    for model, inst in (("bge-m3", ""), ("qwen3-embedding:0.6b", ""), ("qwen3-embedding:0.6b", QI)):
        M, secs = corpus(model, c.texts)
        lat = []
        for q in qs[:12]:
            t0 = time.perf_counter(); oll(model, [inst + q["question"]]); lat.append(time.perf_counter() - t0)
        Qv = oll(model, [inst + q["question"] for q in qs]); Qd = dict(zip([q["id"] for q in qs], Qv))
        r = evaluate(c, W, M, Qd, qs)
        r.update({"dims": int(M.shape[1]), "corpus_embed_s_local_cpu": round(secs, 1) if secs else "cached",
                  "query_embed_local_cpu_s_p50": round(float(np.median(lat)), 3)})
        out[model + (" +instruct" if inst else "")] = r
        print(model, r, flush=True)
    json.dump(out, open(os.path.join(G.HERE, "g5_local_embed.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
