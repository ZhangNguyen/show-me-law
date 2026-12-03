r"""F-E6 (component 4 constraint): Vectorize caps vectors at 1536 dims, qwen3-embedding-8b gives 4096. Qwen3-Embedding is
trained with Matryoshka (MRL) so prefix-truncation + renormalisation is the supported way to shrink. Measured here on the
cached corpus/question vectors (0 API): recall@5 doc+Điều (score.py convention) and P5 context sufficiency per dimension.
Run: python C:\AI\LegalRAG\experiments\F\exp_f6_mrl.py
"""
import os, sys, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import exp_f2_context as F, tree as T
from common import load, split_of, qemb, X
sys.path.insert(0, r"C:\AI\LegalRAG\scripts\eval")
import score as S

def unitnorm(A): return A / np.linalg.norm(A, axis=-1, keepdims=True)

def main():
    W = F.World(); Q0 = qemb(); M0 = W.M.copy()
    qs = [q for n in ("v2", "cx") for q in load(n) if q["expected_context_refs"]]
    out = {}
    for d in (4096, 2048, 1536, 1024, 768, 512, 256):
        W.M = unitnorm(M0[:, :d]); Q = {k: unitnorm(v[:d]) for k, v in Q0.items()}
        r = {"dev": [], "holdout": []}; suf = {"dev": [], "holdout": []}
        for q in qs:
            units, _ = X.retrieve(q["question"], Q[q["id"]], W.idx, W.M, "denseR", W.allkeys)
            ret = [X.ref(W.idx, u, W.dk) for u in units[:5]]
            r[split_of(q)].append(S.score_item(q["expected_context_refs"], [], ret, (5,))["recall@5_doc_art"])
            ctx, _ = F.contexts(W, q["question"], Q[q["id"]], F.DEFAULT)
            fc = T.flat(ctx["P5"]); segs = [T.flat(s) for s in q["source_excerpt"].split(" | ") if s.strip()]
            suf[split_of(q)].append(all(s in fc for s in segs))
        out[d] = {g: {"recall@5_doc_art": round(float(np.mean(r[g])), 3), "P5_all_in": f"{sum(suf[g])}/{len(suf[g])}"} for g in r}
        print(d, out[d], flush=True)
    out["storage_MB_per_10k_vectors_float32"] = {d: round(10000 * d * 4 / 2**20, 1) for d in (4096, 1536, 1024, 768)}
    json.dump(out, open(os.path.join(HERE, "f6_mrl.json"), "w"), indent=1)

if __name__ == "__main__":
    main()
