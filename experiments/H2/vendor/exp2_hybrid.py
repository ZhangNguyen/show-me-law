r"""Round-1 experiment 2 (Agent C): BM25 vs dense vs hybrid(RRF) vs hybrid+rerank on legal_benchmark_25,
variants A (question as written) and B (doc number stripped). Logs real OpenRouter cost + latency.
Run: C:\LegalRAG\experiments\C\.venv\Scripts\python.exe C:\LegalRAG\experiments\C\exp2_hybrid.py
"""
import os, sys, json, time, glob, urllib.request
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exp1_bm25 as E

HERE = os.path.dirname(os.path.abspath(__file__))
EMB_MODEL, RR_MODEL = "qwen/qwen3-embedding-8b", "cohere/rerank-4-fast"
KEY = os.environ.get("OPENROUTER_API_KEY", "")  # H: never used (0 OpenRouter calls)
COST = {"embed": 0.0, "rerank": 0.0}

def post(path, body):
    req = urllib.request.Request("https://openrouter.ai/api/v1/" + path, json.dumps(body).encode("utf-8"),
                                 {"Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
    for attempt in range(4):
        try:
            return json.load(urllib.request.urlopen(req, timeout=120))
        except Exception as e:
            if attempt == 3: raise
            time.sleep(2 ** attempt)

def embed(texts):
    r = post("embeddings", {"model": EMB_MODEL, "input": texts})
    COST["embed"] += float(r.get("usage", {}).get("cost", 0) or 0)
    v = np.array([d["embedding"] for d in sorted(r["data"], key=lambda d: d["index"])], dtype=np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)

def rerank(q, docs):
    r = post("rerank", {"model": RR_MODEL, "query": q, "documents": docs, "top_n": len(docs)})
    COST["rerank"] += float(r.get("usage", {}).get("cost", 0) or 0)
    return [x["index"] for x in r["results"]]

def main():
    docs = [E.parse_doc(os.path.basename(f), E.extract(f)) for f in sorted(glob.glob(E.RAW + r"\*.docx"))]
    idx = E.BM25(); texts = []
    for d in docs:
        for c in d["chunks"]:
            idx.add(c["text"], {"key": d["key"], "dieu": c["dieu"], "file": d["file"]}); texts.append(c["text"][:6000])
    cache = os.path.join(HERE, "emb_qwen3_8b.npy")
    if os.path.exists(cache) and len(np.load(cache)) == len(texts):
        M = np.load(cache); t_emb = None
    else:
        t0 = time.perf_counter(); M = np.vstack([embed(texts[i:i + 64]) for i in range(0, len(texts), 64)])
        t_emb = time.perf_counter() - t0; np.save(cache, M)
    qs = [json.loads(l) for l in open(E.EVAL, encoding="utf-8")]
    out = {"corpus_embed_s": t_emb, "n_chunks": len(texts)}; lat = {"q_embed": [], "rerank": []}
    for var in "AB":
        qtext = [q["question"] if var == "A" else E.NUM_RE.sub(" ", q["question"]) for q in qs]
        t0 = time.perf_counter(); Q = embed(qtext); lat["q_embed"].append((time.perf_counter() - t0) / len(qs))
        for method in ["bm25", "dense", "hybrid", "hybrid+rerank"]:
            hits = {k: [0, 0] for k in (1, 3, 5, 10)}; n_art = 0
            for qi, q in enumerate(qs):
                bm = [i for i, _ in idx.search(qtext[qi], 50)]
                dn = list(np.argsort(-(M @ Q[qi]))[:50])
                if method == "bm25": top = bm
                elif method == "dense": top = dn
                else:
                    s = {}
                    for lst in (bm, dn):
                        for r, i in enumerate(lst): s[int(i)] = s.get(int(i), 0) + 1 / (60 + r)
                    top = sorted(s, key=lambda i: -s[i])
                    if method == "hybrid+rerank":
                        cand = top[:30]; t0 = time.perf_counter()
                        order = rerank(qtext[qi], [texts[i][:4000] for i in cand]); lat["rerank"].append(time.perf_counter() - t0)
                        top = [cand[j] for j in order]
                top = [int(i) for i in top[:10]]
                exp = q["expected_context_refs"][0]; ek = E.norm_num(exp["doc_number"]); ea = exp["article"]; n_art += bool(ea)
                rd = next((r for r, i in enumerate(top) if idx.meta[i]["key"] == ek), 99)
                ra = next((r for r, i in enumerate(top) if idx.meta[i]["key"] == ek and idx.meta[i]["dieu"] == ea), 99)
                for k in hits: hits[k][0] += rd < k; hits[k][1] += bool(ea) and ra < k
            out[f"{var}_{method}"] = {"doc@1/3/10": "/".join(str(hits[k][0]) for k in (1, 3, 10)) + f" of {len(qs)}",
                                      "art@1/3/10": "/".join(str(hits[k][1]) for k in (1, 3, 10)) + f" of {n_art}"}
    out["latency_s"] = {k: {"p50": round(float(np.median(v)), 3), "max": round(float(np.max(v)), 3)} for k, v in lat.items() if v}
    out["cost_usd"] = COST
    json.dump(out, open(os.path.join(HERE, "exp2_results.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
