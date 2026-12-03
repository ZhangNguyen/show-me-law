r"""D6/A round 2: paired bootstrap (over questions, 2000 reps) of p95 wall time, K1 vs S-J60 [ƯT model]. python a_boot.py"""
import numpy as np
from a_gate import R, O, simulate
rng = np.random.default_rng(6)
for split, S in (("test h4+h5", ("holdout4", "holdout5")), ("holdout5", ("holdout5",)), ("calib", ("dev4", "holdout3"))):
    rows = [r for r in R if r["set"] in S]
    fl = {r["id"]: O[r["id"]]["miss_en"] >= 0.6 for r in rows if r["id"] in O and not r["gate"]}
    tj = {r["id"]: O.get(r["id"], {}).get("_lat") or 0.93 for r in rows}
    k = np.array(simulate(rows, {}, tj, 0, detail=True)); s = np.array(simulate(rows, fl, tj, 0, detail=True))  # (2, n)
    d = []
    for _ in range(2000):
        i = rng.integers(0, k.shape[1], k.shape[1])
        d.append(np.mean([np.percentile(s[j][i], 95) - np.percentile(k[j][i], 95) for j in (0, 1)]))
    lo, hi = np.percentile(d, [2.5, 97.5])
    print(split, "dp95 point", round(float(np.mean([np.percentile(s[j], 95) - np.percentile(k[j], 95) for j in (0, 1)])), 3), "95% CI", round(lo, 3), round(hi, 3),
          "| p99 K1/S", round(float(np.mean([np.percentile(k[j], 99) for j in (0, 1)])), 2), round(float(np.mean([np.percentile(s[j], 99) for j in (0, 1)])), 2))
