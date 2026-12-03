"""Audit of A2 (experiments/D5/A/runs/A2s0_h34.json, read only): (1) part of ΔPerf coming from R (recall) vs A/B/J/U,
(2) split by 'examined' (questions listed in A's why_dev5_base.jsonl = the ones A read to design A2) vs the rest, per set.
d=0 for unchanged questions, n = all questions of holdout3+holdout4 (as A's paired())."""
import sys, json, math
import numpy as np
sys.path.insert(0, r"C:\LegalRAG\scripts\eval"); sys.path.insert(0, "."); import common, score as S
G = {x["id"]: x for x in common.load_set("holdout3") + common.load_set("holdout4")}
res = json.load(open(r"C:\LegalRAG\experiments\D5\A\runs\A2s0_h34.json", encoding="utf-8")); rows = {r["id"]: r for r in res["per_sample"][0]["rows"]}
seen = {json.loads(l)["id"] for l in open(r"C:\LegalRAG\experiments\D5\A\runs\why_dev5_base.jsonl", encoding="utf-8")}
def parts(g, cites, J, ab):
    s = S.score_item(g["expected_context_refs"], cites, [], (10,))
    return {"A": 2.5 * s["cite_doc_art_cov"], "B": 1.5 * s["cite_doc_art_cl_cov"], "J": 3.5 * (J or 0) / 2, "U": 0.75 * (1 - ab)}
d = {k: {} for k in ("tot", "A", "B", "J", "U", "R")}
for i, g in G.items():
    r = rows.get(i)
    if not r or not g["expected_context_refs"]:
        for k in d: d[k][i] = (r["cand"] - r["base"]) if (r and k == "tot") else 0.0
        continue
    pb, pc = parts(g, r["cites_b"], r["Jb"], r["abs_b"]), parts(g, r["cites_c"], r["Jc"], r["abs_c"])
    d["tot"][i] = r["cand"] - r["base"]
    for k in pb: d[k][i] = pc[k] - pb[k]
    d["R"][i] = d["tot"][i] - sum(d[k][i] for k in pb)
ans = [i for i in G if G[i]["expected_context_refs"]]; un = [i for i in G if not G[i]["expected_context_refs"]]
m = lambda ids, k: float(np.mean([d[k][i] for i in ids])) if ids else 0.0
se = lambda ids: float(np.std([d["tot"][i] for i in ids], ddof=1) / math.sqrt(len(ids))) if len(ids) > 1 else 0.0
print(f"ΔPerf = {m(ans,'tot') + m(un,'tot'):+.3f} (ans {m(ans,'tot'):+.3f} ± {se(ans):.3f}, unans {m(un,'tot'):+.3f})  parts(ans): " + " ".join(f"{k} {m(ans,k):+.3f}" for k in ("A", "B", "R", "J", "U")))
for sname, pre in (("holdout3", "h3_"), ("holdout4", "h4_"), ("h34", "h")):
    a = [i for i in ans if i.startswith(pre)]
    for lab, ids in (("examined", [i for i in a if i in seen]), ("not examined", [i for i in a if i not in seen])):
        changed = [i for i in ids if d["tot"][i] != 0]
        print(f"  {sname:8s} {lab:13s} n={len(ids):3d} changed={len(changed):3d} ΔPerf_q {m(ids,'tot'):+.3f} ± {se(ids):.3f}  (contrib. to set Δ: {sum(d['tot'][i] for i in ids)/len(a):+.3f})"
              f"  worse {sum(d['tot'][i] < -0.01 for i in ids)} better {sum(d['tot'][i] > 0.01 for i in ids)}")
