r"""Round 2 (0 LLM): leave-one-out ablation of every context mechanism of pipeline_final on v2 (68) + complex (27 answerable).
A mechanism that loses no question when removed is a candidate to cut (G's rule: show the questions it fixes).
Run: python C:\AI\LegalRAG\experiments\F\exp_r2_ablation.py
"""
import os, sys, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pipeline_final as P, tree as T
from common import load, qemb

def main():
    C = P.Corpus(); Q0 = qemb(); qs = [g for n in ("v2", "cx") for g in load(n) if g["expected_context_refs"]]
    pre = {g["id"]: P.retrieve(C, g["question"], P.unitnorm(Q0[g["id"]][:P.DIMS])) for g in qs}
    res = {}
    for off in [(), ("link",), ("short",), ("header",), ("special",), ("perdoc",), ("ops",), ("xref",), ("fn",), ("nodezoom",), ("linezoom",),
                ("nodezoom", "linezoom"), ("link", "short", "header", "special", "perdoc", "ops", "xref", "fn", "nodezoom", "linezoom")]:
        P.OFF.clear(); P.OFF.update(off); fails, tok = [], []
        for g in qs:
            nodes, docbest, s1, _ = P.retrieve(C, g["question"], P.unitnorm(Q0[g["id"]][:P.DIMS]))
            ctx, *_ = P.assemble(C, g["question"], nodes, docbest)
            fc = T.flat(ctx); segs = [T.flat(s) for s in g["source_excerpt"].split(" | ") if s.strip()]
            if not all(s in fc for s in segs): fails.append(g["id"])
            tok.append(len(ctx) / 3)
        res["-" + "+".join(off) if off else "FULL"] = {"all_in": f"{len(qs) - len(fails)}/{len(qs)}", "tok_p50": int(np.median(tok)),
                                                        "tok_p90": int(np.percentile(tok, 90)), "lost": fails}
        print(off, res[list(res)[-1]], flush=True)
    P.OFF.clear()
    json.dump(res, open(os.path.join(HERE, "r2_ablation.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
