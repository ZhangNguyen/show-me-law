r"""Round-3 (Agent C): per-call latency of query embedding for several OpenRouter embedding models (10 single-question
calls each, sequential). Only latency; quality of other models is NOT measured (corpus is embedded with qwen3-8b only).
Run: C:\AI\LegalRAG\experiments\C\.venv\Scripts\python.exe C:\AI\LegalRAG\experiments\C\exp8b_embed_providers.py
"""
import json, time, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exp2_hybrid as H, exp3_v2 as X
qs = [json.loads(l)["question"] for l in open(X.V2, encoding="utf-8")][:10]
out = {}
for m in ["qwen/qwen3-embedding-8b", "qwen/qwen3-embedding-4b", "baai/bge-m3", "openai/text-embedding-3-small", "google/gemini-embedding-001"]:
    t = []
    for q in qs:
        a = time.perf_counter()
        try:
            r = H.post("embeddings", {"model": m, "input": [q]}); ok = "data" in r
            H.COST["embed"] += float(r.get("usage", {}).get("cost", 0) or 0)
        except Exception as e:
            ok = False
        t.append(time.perf_counter() - a if ok else float("nan"))
    out[m] = {"p50_s": round(float(np.nanmedian(t)), 3), "max_s": round(float(np.nanmax(t)), 3), "fail": int(np.isnan(t).sum())}
    print(m, out[m], flush=True)
out["cost_usd"] = H.COST["embed"]
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "exp8b_embed_providers.json"), "w"), indent=1)
