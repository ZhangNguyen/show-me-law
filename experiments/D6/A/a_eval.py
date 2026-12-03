r"""D6/A: AUC of Jev gate outputs vs the K1 pass-2 trigger label. python a_eval.py <jev_out_tag.json> [...]"""
import json, sys, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
R = {r["id"]: r for r in json.load(open(os.path.join(HERE, "data_dev6.json"), encoding="utf-8")) if not r["gate"]}
def auc(y, s):
    y = np.array(y); s = np.array(s, float); p, n = s[y == 1], s[y == 0]
    if not len(p) or not len(n): return None
    return round(float(((p[:, None] > n[None, :]).sum() + 0.5 * (p[:, None] == n[None, :]).sum()) / (len(p) * len(n))), 3)
# flag direction: higher = more likely to need pass 2
SIGN = {"suff_vi": -1, "suff_en": -1, "miss_en": 1, "cov_en": -1, "ans_en": -1, "s1": -1}
def table(O, subsets=(("calib", ("dev4", "holdout3")), ("test", ("holdout4", "holdout5")), ("all", None))):
    keys = [k for k in next(iter(O.values())) if not k.startswith("_")] + ["s1"]
    for name, S in subsets:
        ids = [i for i in O if S is None or R[i]["set"] in S]
        if not ids: continue
        y = [int(any(R[i]["trig"])) for i in ids]; ya = [i for i in ids if R[i]["answerable"]]
        row = {k: auc(y, [SIGN.get(k, 1) * (R[i]["s1"] if k == "s1" else O[i][k]) for i in ids]) for k in keys}
        rowa = {k: auc([int(any(R[i]["trig"])) for i in ya], [SIGN.get(k, 1) * (R[i]["s1"] if k == "s1" else O[i][k]) for i in ya]) for k in keys}
        print(f"{name:6s} n={len(ids)} pos={sum(y)}  AUC all: {row}\n{'':6s} answerable only n={len(ya)} pos={sum(int(any(R[i]['trig'])) for i in ya)}: {rowa}")
if __name__ == "__main__":
    for f in sys.argv[1:]:
        O = json.load(open(os.path.join(HERE, f))); print(f); table(O)
        L = [o["_lat"] for o in O.values() if o.get("_lat")]; T = [o["_tok"] for o in O.values() if o.get("_tok")]
        if L: print("  latency p50/p95", np.percentile(L, 50).round(3), np.percentile(L, 95).round(3), " tok mean", int(np.mean(T)))
