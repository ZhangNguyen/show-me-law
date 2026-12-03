r"""Round-3 (Agent C): per-question retrieval latency, one question at a time (no batching):
query embedding via OpenRouter (qwen3-embedding-8b) + regex router + dense top-50 over 2,060 Điều-chunks (numpy) +
assembling the top-5 Điều context. Also reports context size in chars/tokens (3.0 chars/token measured in round 2).
Run: C:\AI\LegalRAG\experiments\C\.venv\Scripts\python.exe C:\AI\LegalRAG\experiments\C\exp8_latency.py
"""
import os, sys, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exp1_bm25 as E, exp2_hybrid as H, exp3_v2 as X

def main():
    docs, idx, texts, M = X.build(); dk = {d["key"]: d for d in docs}; allkeys = set(dk)
    qs = [json.loads(l) for l in open(X.V2, encoding="utf-8")]
    t_emb, t_search, ctx_chars = [], [], []
    for q in qs:
        a = time.perf_counter(); qv = H.embed([q["question"]])[0]; b = time.perf_counter()
        units, cbu = X.retrieve(q["question"], qv, idx, M, "denseR", allkeys)
        ctx = "\n".join("\n".join(X.idx_text(texts, cbu[u], 3000)) for u in units[:5]); c = time.perf_counter()
        t_emb.append(b - a); t_search.append(c - b); ctx_chars.append(len(ctx))
    p = lambda v, k: round(float(np.percentile(v, k)), 3)
    out = {"n": len(qs), "embed_s_p50": p(t_emb, 50), "embed_s_p95": p(t_emb, 95), "embed_s_max": p(t_emb, 100),
           "search_ms_p50": p(np.array(t_search) * 1000, 50), "search_ms_p95": p(np.array(t_search) * 1000, 95),
           "ctx_chars_p50": int(np.median(ctx_chars)), "ctx_chars_p90": int(np.percentile(ctx_chars, 90)),
           "ctx_tokens_p50_est": int(np.median(ctx_chars) / 3.0), "embed_cost_usd": H.COST["embed"]}
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "exp8_latency.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))

if __name__ == "__main__":
    main()
