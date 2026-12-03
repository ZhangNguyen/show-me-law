r"""Debate 4 / B round 2: one-step sensitivity of M4f thresholds (0 LLM), measured with bên A's code (experiments\H, read-only)
and the shared yardstick of ctxsuff.py. Context sufficiency split by source: dev-gốc = v2 (nodoc_/valid_) + complex (cx_), never
inspected per question as a holdout; ho/h2 = holdout + holdout2, inspected per question earlier. + prompt tokens (chars/3).
Run: ..\C\.venv\Scripts\python.exe sens_d4.py [--code C:\LegalRAG\experiments\H] > runs\sens_d4.txt   -> runs\sens_d4.json
"""
import os, sys, json, argparse
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
from ctxsuff import segments

M4F = {"EMB": "06b", "S1_HARD": 0.40, "S1_LOW": 0.57, "VERIFY": "v3", "PARSE": "v2", "QUOTE": "v2", "UNITS": "dense",
       "HEADER_CAP": 800, "SPECIAL_CAP": 1500, "SL_NB": 0, "SLICE_CAP": 1500, "TOPN": 1, "PICK_SL": 2, "PROMPT": "v2",
       "EFFECT2": True, "XREF2": True, "XREF_MAX": 2, "XREF_CAP": 1500, "EXP_BUDGET": 4500, "XREF_RANK": True, "XREF_FULL": True,
       "WHOLE_LOW": True}
STEPS = [("WHOLE_S1", [0.47, 0.52, 0.62, 0.67]), ("WHOLE_MAX", [15000, 20000, 40000, 60000]), ("XREF_MAX", [1, 3]),
         ("XREF_CAP", [1000, 2000]), ("EXP_BUDGET", [3000, 6000]),
         ("XREF_RANK", [False]), ("XREF_FULL", [False]), ("EFFECT2", [False]), ("XREF2", [False]), ("WHOLE_LOW", [False])]
VARIANTS = [("M4f", {})] + [(f"{k}={v}", {k: v}) for k, vs in STEPS for v in vs] + [
    ("M4f+SUBQ", {"SUBQ": True}), ("M2-A-final", {"EFFECT2": False, "XREF2": False, "WHOLE_LOW": False})]
SRC = {"nodoc": "v2", "valid": "v2", "cx": "complex", "ho": "holdout", "h2": "holdout2"}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--code", default=r"C:\LegalRAG\experiments\H"); a = ap.parse_args()
    sys.path.insert(0, os.path.join(a.code, "vendor")); sys.path.insert(0, a.code)
    import h_core as H
    H.CFG.update(M4F); H.GP.P.update({"S1_HARD": 0.40, "S1_LOW": 0.57})
    qs = H.load_set("dev4"); W = H.HWorld(); Q, _ = H.qembed([x["question"] for x in qs])
    base_cfg = dict(H.CFG); out = {}
    for name, ov in VARIANTS:
        H.CFG.clear(); H.CFG.update(base_cfg); H.CFG.update(ov); rows = {}
        for x in qs:
            c = H.contexts(W, "M2", x["question"], Q[x["question"]]); ctx = H.T.flat("\n".join(t for _, t in c["blocks"]))
            segs = [H.T.flat(s) for s in segments(x)]
            rows[x["id"]] = {"suff": bool(segs) and all(s in ctx for s in segs), "ans": bool(x["expected_context_refs"]) and bool(segs),
                             "tok": len(H.gen_prompt(x["question"], c["blocks"])) / 3, "src": SRC[x["id"].split("_")[0]],
                             "cat": x.get("category", "")}
        grp = lambda f: [i for i in rows if f(rows[i])]
        dev, ho = grp(lambda r: r["src"] in ("v2", "complex")), grp(lambda r: r["src"] in ("holdout", "holdout2"))
        tok = lambda ids: (int(np.mean([rows[i]["tok"] for i in ids])), int(np.percentile([rows[i]["tok"] for i in ids], 90)))
        sf = lambda ids: f"{sum(rows[i]['suff'] for i in ids if rows[i]['ans'])}/{sum(rows[i]['ans'] for i in ids)}"
        out[name] = {"suff_all": sf(dev + ho), "suff_devgoc": sf(dev), "suff_ho_h2": sf(ho),
                     **{f"suff_{s}": sf(grp(lambda r, s=s: r["src"] == s)) for s in ("v2", "complex", "holdout", "holdout2")},
                     "tok_all": tok(list(rows)), "tok_devgoc": tok(dev), "tok_ho_h2": tok(ho),
                     "suff_ids": sorted(i for i in rows if rows[i]["ans"] and rows[i]["suff"]),
                     "rows": rows}
        print(json.dumps({k: v for k, v in {"cfg": name, **out[name]}.items() if k not in ("suff_ids", "rows")}, ensure_ascii=False), flush=True)
    ref = set(out["M4f"]["suff_ids"])
    for name in out:
        s = set(out[name]["suff_ids"]); print(name, "vs M4f: +", sorted(s - ref), " -", sorted(ref - s))
    json.dump(out, open(os.path.join(HERE, "runs", "sens_d4.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)

if __name__ == "__main__":
    main()
