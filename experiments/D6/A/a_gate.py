r"""D6/A round 2: parallel speculative gate S (a_model.simulate, mode spec) for several gates, split calib / test / h5.
Jev answers exist only for sampled questions (all triggered + random negatives), so:
  latency: exact (only flagged TRIGGERED questions change latency, and every triggered question was sent to Jev);
  USD: simulate() on the sample + wasted speculative pass 2 of UNSAMPLED negatives extrapolated with the sampled FPR [ƯT].
tj = the question's own measured Jev latency (ledger value in jev_out_*), else p95 0.93 s.  python a_gate.py"""
import os, json, numpy as np
from a_model import simulate, gcost
HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "data_dev6.json"), encoding="utf-8"))
O = {**json.load(open(os.path.join(HERE, "jev_out_calibA.json"))), **json.load(open(os.path.join(HERE, "jev_out_test.json")))}
O2 = np.median([c["out_chars"] for r in R for cs in r["K1_calls"] for c in cs if c["kind"] == "gen2"])
JTOK = int(np.mean([o["_tok"] for o in O.values()]))  # ~1300 tokens, 3 keys

def gates():
    g = {"K1 (no gate)": (lambda r: False, False), "S-all (always speculate, no Jev)": (lambda r: True, False)}
    for t in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8): g[f"Jev miss_en>={t}"] = (lambda r, t=t: O[r["id"]]["miss_en"] >= t, True)
    for t in (0.6, 0.62, 0.65, 0.68, 0.7): g[f"s1<{t} (free)"] = (lambda r, t=t: r["s1"] < t, False)
    for t in (0.5, 0.6): g[f"Jev miss_en>={t} OR s1<0.6"] = (lambda r, t=t: O[r["id"]]["miss_en"] >= t or r["s1"] < 0.6, True)
    return g

def run(rows, name, f, jev):
    act = [r for r in rows if not r["gate"]]
    samp = [r for r in act if r["id"] in O] if jev else act
    unsamp_neg = [r for r in act if r["id"] not in O and not any(r["trig"])] if jev else []
    fl = {r["id"]: f(r) for r in samp}
    tj = {r["id"]: O.get(r["id"], {}).get("_lat") or 0.93 for r in rows}
    s = simulate(rows, fl, tj, JTOK if jev else 0)
    neg = [r for r in samp if not any(r["trig"])]; pos = [r for r in samp if any(r["trig"])]
    fpr = np.mean([fl[r["id"]] for r in neg]) if neg else 0.0
    extra = sum(fpr * gcost(r["p2_chars"], O2) for r in unsamp_neg if not r["p2_same"]) / len(rows)
    return {"gate": name, "TPR": round(float(np.mean([fl[r["id"]] for r in pos])), 2), "FPR": round(float(fpr), 3),
            "usd": round(s["usd"] + extra, 5), "p50": s["p50"], "p95": s["p95"], "ttft50": s["ttft50"]}

if __name__ == "__main__":
    out = {}
    for split, S in (("calib dev4+h3", ("dev4", "holdout3")), ("test h4+h5", ("holdout4", "holdout5")), ("holdout5", ("holdout5",))):
        rows = [r for r in R if r["set"] in S]; print(f"== {split} (n={len(rows)})"); out[split] = []
        for name, (f, jev) in gates().items():
            x = run(rows, name, f, jev); out[split].append(x); print("  ", x)
    json.dump(out, open(os.path.join(HERE, "gate_sim.json"), "w"), indent=1)
