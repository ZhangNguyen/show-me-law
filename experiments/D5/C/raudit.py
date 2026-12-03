"""Audit of B's R (experiments/D5/B/runs, read only), refs=expand versions from expand_refs.py: per-question Δ (mean of 2 samples),
split 'examined' (ids in B's rescue0_base.json = questions B read: refused at base) vs rest, per subset (dev4/holdout3/holdout4)."""
import sys, json, math
import numpy as np
sys.path.insert(0, r"C:\LegalRAG\experiments\H2"); sys.path.insert(0, "."); import protocol as PR, common
gold = common.load_set("dev5")
B = PR.config(gold, [f"runs/BbaseX_s{n}_dev5.jsonl" for n in (0, 1)]); C = PR.config(gold, [f"runs/BRX_s{n}_dev5.jsonl" for n in (0, 1)])
seen = {r["id"] for r in json.load(open(r"C:\LegalRAG\experiments\D5\B\runs\rescue0_base.json", encoding="utf-8"))}
pre = {"dev4": lambda i: not i.startswith(("h3_", "h4_")), "holdout3": lambda i: i.startswith("h3_"), "holdout4": lambda i: i.startswith("h4_")}
for s, f in pre.items():
    a = [g["id"] for g in gold if f(g["id"]) and g["expected_context_refs"]]
    d = {i: C["mean_q"][i][1] - B["mean_q"][i][1] for i in a}
    for lab, ids in (("examined", [i for i in a if i in seen]), ("not examined", [i for i in a if i not in seen])):
        v = np.array([d[i] for i in ids]) if ids else np.zeros(1)
        print(f"{s:8s} {lab:13s} n={len(ids):3d} changed={int((v != 0).sum()):3d} ΔPerf_q {v.mean():+.3f} ± {v.std(ddof=1)/math.sqrt(len(v)) if len(v)>1 else 0:.3f}"
              f"  contrib {v.sum()/len(a):+.3f}  worse {(v < -0.01).sum()} better {(v > 0.01).sum()}")
