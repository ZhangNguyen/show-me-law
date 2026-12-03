"""Read a run_llm.py result: paired dPerf ± SE (whole set, unchanged questions d=0), per category, biggest wins/losses,
token/USD/Time deltas [ƯT] (rubric 06 price + wall model; out tokens measured on the changed questions).
Usage: analyze_llm.py runs/<tag>_<set>.json"""
import sys, json, math, collections
import numpy as np
import a_core as A
import run_llm as R
res = json.load(open(sys.argv[1], encoding="utf-8")); qs = A.H.load_set(res["set"])
print("paired", R.paired(qs, res))
cat = {x["id"]: x["category"] for x in qs}
for s, ps in enumerate(res["per_sample"]):
    rows = ps["rows"]; byc = collections.defaultdict(list)
    for r in rows: byc[r["cat"]].append(r["cand"] - r["base"])
    print(f"sample {s}: changed {ps['n_changed']}, in_tok mean base/cand {ps['in_tok_mean'][0]:.0f}/{ps['in_tok_mean'][1]:.0f}, t_det p50 {ps['t_det_p50']}")
    n_cat = collections.Counter(cat.values())
    for c, v in sorted(byc.items()):
        print(f"  {c:20s} n={n_cat[c]:3d} changed={len(v):3d} sum d={sum(v):+.2f} mean over cat={sum(v) / n_cat[c]:+.3f} wins={sum(x > 0 for x in v)} losses={sum(x < 0 for x in v)}")
    rs = sorted(rows, key=lambda r: r["cand"] - r["base"])
    print("  worst:", [(r["id"], round(r["cand"] - r["base"], 2), r["Jb"], r["Jc"], r["abs_b"], r["abs_c"]) for r in rs[:6]])
    print("  best :", [(r["id"], round(r["cand"] - r["base"], 2), r["Jb"], r["Jc"], r["abs_b"], r["abs_c"]) for r in rs[-8:]])
    ob = np.mean([r["out_b"] / 3 for r in rows if r["out_b"]]); oc = np.mean([r["out_c"] / 3 for r in rows if r["out_c"]])
    tb, tc = ps["in_tok_mean"]
    usd = lambda i, o: i * 0.25e-6 + o * 1.5e-6 + 1024 * 0.01e-6 + 0.0118e-6 * 30
    ub, uc = usd(tb, ob), usd(tc, oc)
    print(f"  out_tok mean (changed q) base/cand {ob:.0f}/{oc:.0f}; USD/q [ƯT] {ub:.5f} -> {uc:.5f}; dCost [ƯT] {-2 * math.log2(uc / ub):+.2f};"
          f" wall/q [ƯT] {1.8 + 0.0737 * tb / 1000 + 5.59 * ob / 1000:.2f} -> {1.8 + 0.0737 * tc / 1000 + 5.59 * oc / 1000:.2f} s")
    print("  abstain base/cand on changed:", sum(r["abs_b"] for r in rows), sum(r["abs_c"] for r in rows))
