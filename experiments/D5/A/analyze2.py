r"""Read run2.py outputs: paired dPerf ± SE (answerable / unanswerable split, d = 0 outside D), 'soi' (the 30 dev5 questions
whose missing context A read in round 1, why_dev5_base.jsonl) vs rest, per category, and [ƯT] USD / wall / TTFT p50 (rubric 06).
Usage: analyze2.py <tag> <set> [<set2> ...]   (sets pooled, e.g. holdout3 holdout4 dev4)"""
import os, sys, json, math, glob, collections
import numpy as np
import a_core as A
SOI = {json.loads(l)["id"] for l in open(os.path.join(A.A_DIR, "runs", "why_dev5_base.jsonl"), encoding="utf-8")}
PAIRS = [("cand", "base"), ("candP", "base"), ("candP", "baseP"), ("baseP", "base"), ("cand_blockrefs", "base_blockrefs")]

def load(tag, sets):
    files = {st: sorted(glob.glob(os.path.join(A.A_DIR, "runs", f"r2_{tag}_{st}_s*.json"))) for st in sets}
    runs = {st: [json.load(open(f, encoding="utf-8")) for f in fs] for st, fs in files.items()}
    return runs

def paired(runs, c, b, ids_filter=None):
    d, kind = {}, {}
    for st, rs in runs.items():
        for r in rs:
            for i, k in r["kind"].items():
                kind[i] = k; d.setdefault(i, []).append(r["per"][c][i] - r["per"][b][i] if i in r["per"][c] else 0.0)
    out = {}
    for k in ("a", "u"):
        v = np.array([np.mean(d[i]) for i in d if kind[i] == k and (ids_filter is None or ids_filter(i))])
        out[k] = (float(v.mean()) if len(v) else 0.0, float(v.std(ddof=1) / math.sqrt(len(v))) if len(v) > 1 else 0.0, len(v), int((v > 0).sum()), int((v < 0).sum()))
    dp = out["a"][0] + out["u"][0]; se = math.sqrt(out["a"][1] ** 2 + out["u"][1] ** 2)
    return dp, se, out

def lat(runs):
    rows = []
    for st, rs in runs.items():
        for r in rs:
            for i, (tb, tc) in r["tok"].items():
                gb, gc = r["gate"][i]; ob, oc = r["out"][i]; db, dc = r["t_det"][i]
                rows.append((None if gb else tb, None if gc else tc, ob, oc, db, dc))
    def stats(ix_in, ix_out, ix_det):
        tt = [0.05 + 0.15 + x[ix_det] / 1000 + (1.80 + 0.0737 * x[ix_in] / 1000 if x[ix_in] is not None else 0) for x in rows]
        wall = [t + 5.59 * x[ix_out] / 1000 for t, x in zip(tt, rows)]
        usd = [0.25e-6 * (x[ix_in] or 0) + 1.5e-6 * x[ix_out] + 1024 * 0.01e-6 + 0.0118e-6 * 30 for x in rows]
        return {"usd": float(np.mean(usd)), "wall_p50": float(np.percentile(wall, 50)), "wall_p95": float(np.percentile(wall, 95)), "ttft_p50": float(np.percentile(tt, 50)),
                "in_tok": float(np.mean([x[ix_in] for x in rows if x[ix_in] is not None]))}
    return stats(0, 2, 4), stats(1, 3, 5)

if __name__ == "__main__":
    tag, sets = sys.argv[1], sys.argv[2:]
    runs = load(tag, sets); print({st: len(rs) for st, rs in runs.items()}, "samples")
    for c, b in PAIRS:
        dp, se, o = paired(runs, c, b)
        print(f"{c:15s} vs {b:15s}: dPerf {dp:+.3f} ± {se:.3f} [{'better' if dp > 2 * se else 'worse' if dp < -2 * se else 'tie'}]  ans {o['a'][0]:+.3f}±{o['a'][1]:.3f} (n={o['a'][2]}, +{o['a'][3]}/-{o['a'][4]})"
              f"  unans {o['u'][0]:+.3f}±{o['u'][1]:.3f} (n={o['u'][2]}, +{o['u'][3]}/-{o['u'][4]})")
    for c, b in PAIRS[:3]:
        for name, f in (("soi", lambda i: i in SOI), ("rest", lambda i: i not in SOI)):
            dp, se, o = paired(runs, c, b, f)
            print(f"  {c} vs {b} [{name}] ans-part {o['a'][0]:+.3f} ± {o['a'][1]:.3f} n={o['a'][2]} +{o['a'][3]}/-{o['a'][4]}")
    cats = {x["id"]: x["category"] for st in sets for x in A.H.load_set(st)}
    for c, b in (("cand", "base"), ("candP", "base")):
        line = []
        for cat in sorted(set(cats.values())):
            dp, se, o = paired(runs, c, b, lambda i: cats[i] == cat); k = "a" if cat != "unanswerable" else "u"
            line.append(f"{cat} {o[k][0]:+.2f} (+{o[k][3]}/-{o[k][4]})")
        print(f"  by cat {c} vs {b}:", "; ".join(line))
    sb, sc = lat(runs)
    print("[ƯT] base", {k: round(v, 5) for k, v in sb.items()}); print("[ƯT] cand", {k: round(v, 5) for k, v in sc.items()})
