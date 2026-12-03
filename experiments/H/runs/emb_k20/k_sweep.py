"""K sweep for M2-A-final: context sufficiency (0 LLM) + tokens, same measure as H2/ctxsuff.py. Output JSON to argv[1]."""
import os, sys, json, re, statistics
H_DIR = r"C:\LegalRAG\experiments\H"
sys.path.insert(0, os.path.join(H_DIR, "vendor")); sys.path.insert(0, H_DIR)
import h_core as H

BASE = json.load(open(os.path.join(H_DIR, "runs", "FROZEN_d4.json"), encoding="utf-8"))["configs"]["M2-A-final"]["cfg"]
VARIANTS = {  # TOP1 = Điều of the top document, TOPN = Điều of each other selected document
    "base(TOP1=5,TOPN=1)": {},
    "K10": {"TOP1": 10, "TOPN": 3},
    "K20": {"TOP1": 20, "TOPN": 5},
    "K20+NDOC5": {"TOP1": 20, "TOPN": 5, "NDOC": 5},
}

def segments(x):
    out = []
    for part in str(x.get("source_excerpt") or "").split(" | "):
        out += [s.strip(" .;,") for s in re.split(r"\s*(?:\.\.\.|…)\s*", part)]
    return [s for s in out if len(s) >= 8]

DEFAULT = dict(H.CFG)
H.CFG.update(BASE)  # must precede qembed: default CFG is EMB=8b (OpenRouter)
assert H.CFG["EMB"] == "06b"
W = H.HWorld(); res = {}
for set_name in ("dev4", "holdout3"):
    qs = H.load_set(set_name); Q, _ = H.qembed([x["question"] for x in qs])
    for vn, v in VARIANTS.items():
        H.CFG.clear(); H.CFG.update(DEFAULT); H.CFG.update(BASE); H.CFG.update(v); H.GP.P.update({"S1_HARD": H.CFG["S1_HARD"], "S1_LOW": H.CFG["S1_LOW"]})
        suff, toks, by_cat = [], [], {}
        for x in qs:
            segs = [H.T.flat(s) for s in segments(x)]
            if not (x["expected_context_refs"] and segs): continue
            c = H.contexts(W, "M2", x["question"], Q[x["question"]])
            ctx = H.T.flat("\n".join(t for _, t in c["blocks"]))
            ok = all(s in ctx for s in segs); suff.append(ok)
            toks.append(len(H.gen_prompt(x["question"], c["blocks"])) / 3)
            by_cat.setdefault(x.get("category", ""), []).append(ok)
        toks.sort()
        res[f"{set_name} | {vn}"] = {"suff": f"{sum(suff)}/{len(suff)}", "tok_mean": round(statistics.mean(toks)),
                                     "tok_p90": round(toks[int(0.9 * (len(toks) - 1))]),
                                     "by_cat": {k: f"{sum(v)}/{len(v)}" for k, v in sorted(by_cat.items())}}
        print(set_name, vn, res[f"{set_name} | {vn}"]["suff"], res[f"{set_name} | {vn}"]["tok_mean"], flush=True)
json.dump(res, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
