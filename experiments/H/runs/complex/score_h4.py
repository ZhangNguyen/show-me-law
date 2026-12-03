"""Judge (gpt-6.1-sol via codex) + rubric 06/R1-R2 for holdout4: base vs M2-AD, 2 samples each. Writes final_holdout4.json."""
import os, sys, json, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); H2 = r"C:\LegalRAG\experiments\H2"
sys.path.insert(0, os.path.join(H2, "vendor")); sys.path.insert(0, H2)
import h_core, judge, protocol as PR
h_core.SETS["holdout4"] = ["holdout4_blind.jsonl"]
gold = h_core.load_set("holdout4"); G = {g["id"]: g for g in gold}
CF = {"base": [os.path.join(HERE, f"h4base_s{n}_holdout4.jsonl") for n in (0, 1)],
      "M2-AD": [os.path.join(HERE, f"h4AD_s{n}_holdout4.jsonl") for n in (0, 1)]}
for fs in CF.values():
    for f in fs:
        if not os.path.exists(f.replace(".jsonl", ".judge_sol.json")):
            _, miss = judge.judge_file(f); assert not miss, (f, miss)
C = {k: PR.config(gold, fs) for k, fs in CF.items()}
out = {"summary": {k: PR.summary(k, c) for k, c in C.items()}, "paired_AD_vs_base": PR.paired(C["base"], C["M2-AD"]),
       "usd": {k: float(np.mean(c["usd_s"])) for k, c in C.items()}, "by_cat": {}}
for k, fs in CF.items():
    agg = collections.defaultdict(list)
    for f in fs:
        for i, v in json.load(open(f.replace(".jsonl", ".judge_sol.json"))).items(): agg[G[i]["category"]].append(v / 2)
    out["by_cat"][k] = {c: f"J={np.mean(v):.2f} (n={len(v) // 2})" for c, v in sorted(agg.items())}
json.dump(out, open(os.path.join(HERE, "final_holdout4.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
