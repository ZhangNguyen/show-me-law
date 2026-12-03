r"""Agent G round 1, exp G1b (no LLM, EXPLORATORY: designed after seeing G1 holdout -> holdout is contaminated for it).
G_union = C_base context  +  G_docdiv extras (header + effect Điều of every doc within delta of top doc, 1-hop linked doc,
in-doc lexical zoom windows). Reports which gold segments are still missing.
Run: set PYTHONDONTWRITEBYTECODE=1 & C:\AI\LegalRAG\experiments\C\.venv\Scripts\python.exe C:\AI\LegalRAG\experiments\G\g1b_union.py
"""
import json, os
import numpy as np
import common as G, g1_context as X

def g_union(c, L, q, u, cb, ds, delta=0.02):
    a, ua = X.c_base(c, u, cb)
    b, ub = X.g_docdiv(c, L, q, u, cb, ds, delta, per_doc=(0, 0, 0))  # extras only: header/effect/xref-none/zoom/link
    return a + "\n" + b, ua | ub

def main():
    c = G.Corpus(); L = X.Lines(c)
    v2, cx = G.load(G.V2), G.load(G.CX); split = G.split_complex(cx)
    Qv, Qc = G.qemb("v2", [q["question"] for q in v2]), G.qemb("cx", [q["question"] for q in cx])
    pol = {"C_base": lambda c, L, q, u, cb, ds: X.c_base(c, u, cb), "G_union": g_union}
    out = {}
    for dims in (4096, 1024):
        Qc_, Qv_ = Qc, Qv
        rc = X.evaluate(c, L, cx, Qc_, dims, pol, split); rv = X.evaluate(c, L, v2, Qv_, dims, pol)
        out[dims] = {s: X.summarize(rc, list(pol), lambda r, s=s: r["split"] == s) for s in ("dev", "holdout")}
        out[dims]["v2"] = X.summarize(rv, list(pol))
        out[dims]["fails"] = {n: [(r["id"], round(r[n]["seg"], 2)) for r in rc + rv if not r[n]["all"]] for n in pol}
    # missing segments for G_union @1024
    Md = c.M[:, :1024]; Md = Md / np.linalg.norm(Md, axis=1, keepdims=True)
    miss = {}
    for q, qv in zip(cx, Qc):
        if not q["expected_context_refs"]: continue
        qv = qv[:1024] / np.linalg.norm(qv[:1024]); u, cb, ds = X.unit_rank(c, Md @ qv)
        ctx = G.norm(g_union(c, L, q["question"], u, cb, ds)[0])
        m = [s[:90] for s in (G.norm(x) for x in q["source_excerpt"].split(" | ")) if s and s not in ctx]
        if m: miss[q["id"]] = {"missing": m, "top_docs": [c.dk[k]["so_hieu"] for k in sorted(ds, key=lambda k: -ds[k])[:4]]}
    out["union_missing_1024"] = miss
    json.dump(out, open(os.path.join(G.HERE, "g1b_union.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
