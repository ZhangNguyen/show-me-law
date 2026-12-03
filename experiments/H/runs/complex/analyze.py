"""AUC of each pre-LLM signal for (a) 'complex' category and (b) base-context insufficiency; adaptive-K policy sweep."""
import json, sys, numpy as np
rows = json.load(open(sys.argv[1], encoding="utf-8")); A = [r for r in rows if r["answerable"]]
def auc(score, y):
    p = [s for s, t in zip(score, y) if t]; n = [s for s, t in zip(score, y) if not t]
    return sum((a > b) + 0.5 * (a == b) for a in p for b in n) / max(1, len(p) * len(n))
cx = [r["cat"] in ("multi_hop", "multi_doc") for r in A]; bad = [not r["base"]["suff"] for r in A]
print(f"n={len(A)} complex={sum(cx)} base_insufficient={sum(bad)}")
for s, sign in [("nsub", 1), ("s1", -1), ("gap12", -1), ("nclose", 1), ("agree", -1), ("umargin", -1), ("qlen", 1), ("marks", 1)]:
    v = [sign * r["sig"][s] for r in A]
    print(f"  {s:8s} AUC complex {auc(v, cx):.2f}   AUC insufficient {auc(v, bad):.2f}")
print("insufficient by category:", {c: f"{sum(1 for r,b in zip(A,bad) if b and r['cat']==c)}/{sum(1 for r in A if r['cat']==c)}" for c in sorted({r['cat'] for r in A})})
print("\nfailures (base):")
for r in A:
    if not r["base"]["suff"]: print(f"  {r['id']:14s} {r['cat']:18s} dense_depth {r['depth_dense']:4d} bm25_depth {r['depth_bm25']:4d} overlap {r['overlap']:.2f} K20 {r['K20']['suff']} SUBQ {r['SUBQ']['suff']} s1 {r['sig']['s1']:.3f} umargin {r['sig']['umargin']:.3f} nsub {r['sig']['nsub']}")
d = np.array([r["depth_dense"] for r in A]); b = np.array([r["depth_bm25"] for r in A]); o = np.array([r["overlap"] for r in A])
low = o < np.median(o)
print(f"\noverlap median {np.median(o):.2f}; depth_dense>5: low-overlap {np.mean(d[low]>5):.0%} vs high {np.mean(d[~low]>5):.0%}; depth_bm25>5: low {np.mean(b[low]>5):.0%} vs high {np.mean(b[~low]>5):.0%}")
print("\nadaptive K20 policy (flag -> K20 context):")
def pol(flag):
    s = sum((r["K20"] if f else r["base"])["suff"] for r, f in zip(A, flag)); t = np.mean([(r["K20"] if f else r["base"])["tok"] for r, f in zip(A, flag)])
    return f"suff {s}/{len(A)} tok~{t:.0f} flagged {sum(flag)}"
print("  never      ", pol([False]*len(A))); print("  always     ", pol([True]*len(A)))
for th in (0.02, 0.03, 0.04, 0.05, 0.06):
    print(f"  umargin<{th}", pol([r["sig"]["umargin"] < th for r in A]))
for th in (0.55, 0.6, 0.65):
    print(f"  s1<{th}    ", pol([r["sig"]["s1"] < th for r in A]))
print("  nsub>=2    ", pol([r["sig"]["nsub"] >= 2 for r in A]))
print("  nclose>=2  ", pol([r["sig"]["nclose"] >= 2 for r in A]))
