r"""Agent G round 1, exp G1c (no LLM, EXPLORATORY like G1b): G_union + "short-doc rule": for each of the top-2 docs
(within delta), if the sum of its Điều bodies (each capped at `ucap` chars) <= T, include ALL its Điều (capped).
T chosen on complex DEV; holdout reported but already seen in G1 (contaminated) -> v2 is the cleaner regression check.
"""
import json, os
import numpy as np
import common as G, g1_context as X, g1b_union as U

def shortdoc(c, L, q, u, cb, ds, T, ucap=3000, delta=0.02):
    ctx, used = U.g_union(c, L, q, u, cb, ds, delta)
    docs = sorted(ds, key=lambda k: -ds[k]); top = ds[docs[0]]
    add = []
    for k in [k for k in docs[:2] if ds[k] >= top - delta]:
        us = [x for x in dict.fromkeys(c.unit_of[i] for i in c.by_doc[k]) if not x[1].startswith("#")]
        tot = sum(min(ucap, sum(len(c.body(i)) for i in c.by_unit[x])) for x in us)
        if us and tot <= T:
            add += [X.utext(c, c.by_unit[x], ucap) for x in us if x not in used]; used |= set(us)
    return ctx + "\n" + "\n".join(add), used

def main():
    c = G.Corpus(); L = X.Lines(c)
    v2, cx = G.load(G.V2), G.load(G.CX); split = G.split_complex(cx)
    Qv, Qc = G.qemb("v2", [q["question"] for q in v2]), G.qemb("cx", [q["question"] for q in cx])
    out = {"tune_dev_1024": {}}
    for T in (4000, 8000, 12000, 20000):
        rc = X.evaluate(c, L, cx, Qc, 1024, {"S": lambda c, L, q, u, cb, ds, T=T: shortdoc(c, L, q, u, cb, ds, T)}, split)
        out["tune_dev_1024"][T] = X.summarize(rc, ["S"], lambda r: r["split"] == "dev")["S"]
    best = max(out["tune_dev_1024"], key=lambda t: (out["tune_dev_1024"][t]["seg_cov"], -out["tune_dev_1024"][t]["tok_p50_est"]))
    out["T_chosen"] = best
    pol = {"C_base": lambda c, L, q, u, cb, ds: X.c_base(c, u, cb), "G_union": U.g_union,
           "G_short": lambda c, L, q, u, cb, ds: shortdoc(c, L, q, u, cb, ds, best),
           "whole_top2": lambda c, L, q, u, cb, ds: ("\n".join(c.full[k] for k in sorted(ds, key=lambda k: -ds[k])[:2]), None)}
    rc = X.evaluate(c, L, cx, Qc, 1024, pol, split); rv = X.evaluate(c, L, v2, Qv, 1024, pol)
    out["final_1024"] = {s: X.summarize(rc, list(pol), lambda r, s=s: r["split"] == s) for s in ("dev", "holdout")}
    out["final_1024"]["v2"] = X.summarize(rv, list(pol))
    out["final_1024"]["fails"] = {n: [(r["id"], round(r[n]["seg"], 2)) for r in rc + rv if not r[n]["all"]] for n in pol}
    json.dump(out, open(os.path.join(G.HERE, "g1c_shortdoc.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
