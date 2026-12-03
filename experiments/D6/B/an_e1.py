r"""Analyse E1 (Jev doc noul on multi_doc): AUC vs fused rank, and the 'add docs with p>tau' policy, calibrated per split."""
import json, os
def roc_auc_score(y, s):  # Mann-Whitney, ties = 0.5
    P = [b for a, b in zip(y, s) if a]; N = [b for a, b in zip(y, s) if not a]
    return sum((p > n) + 0.5 * (p == n) for p in P for n in N) / (len(P) * len(N))
assert roc_auc_score([1, 0, 1, 0], [0.9, 0.1, 0.5, 0.5]) == 0.875
HERE = os.path.dirname(os.path.abspath(__file__))
R = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, "jev_e1.jsonl"), encoding="utf-8"))}
D = {r["id"]: r for r in json.load(open(os.path.join(HERE, "diag_dev6.json"), encoding="utf-8"))}
y, pj, pr = [], [], []
for r in R.values():
    for i, k in enumerate(r["cands"]):
        y.append(k in r["gold"]); pj.append(r["answers"][f"d{i}"]["noul"]); pr.append(-i)
print("n q", len(R), "pairs", len(y), "gold", sum(y))
print("AUC gold-doc: Jev", round(roc_auc_score(y, pj), 3), "| fused rank", round(roc_auc_score(y, pr), 3))
y2 = [a for a, b in zip(y, pr) if b < 0]; print("AUC excl. rank-0: Jev", round(roc_auc_score(y2, [a for a, b in zip(pj, pr) if b < 0]), 3), "| rank", round(roc_auc_score(y2, [b for b in pr if b < 0]), 3))
split = lambda i: "cal" if D[i]["sub"] in ("dev4", "holdout3") else "test"
def policy(ids, tau, maxadd=2):
    full0 = full1 = add = 0
    for i in ids:
        r = R[i]; sel = list(r["sel"]); g = set(r["gold"])
        full0 += g <= set(sel)
        extra = [k for j, k in enumerate(r["cands"]) if k not in sel and r["answers"][f"d{j}"]["noul"] > tau][:maxadd]
        add += len(extra); full1 += g <= set(sel + extra)
    return full0, full1, add
for sp in ("cal", "test"):
    ids = [i for i in R if split(i) == sp]
    print(sp, len(ids), "q; all-gold-docs-in-sel K1 / with Jev add (tau: full, +docs):",
          {t: policy(ids, t)[1:] for t in (0.3, 0.5, 0.7, 0.8)}, "K1", policy(ids, 0.5)[0])
for i in R:
    if D[i]["miss_doc"]:
        r = R[i]; print(i, [(k, r["answers"][f"d{j}"]["noul"], "G" if k in r["gold"] else "", "S" if k in r["sel"] else "") for j, k in enumerate(r["cands"])])
