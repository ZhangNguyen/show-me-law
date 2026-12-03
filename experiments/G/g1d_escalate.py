r"""Agent G round 1, exp G1d (no LLM): conditional escalation. Trigger = 2nd doc's dense score within `delta` of the
top doc (multi-doc signal, no LLM). Triggered -> whole text of top-2 docs (each capped at `cap` chars) + G_union;
else G_union.  delta and cap chosen on complex DEV; report trigger rate + tokens on v2 (unseen by this rule) and holdout.
"""
import json, os
import numpy as np
import common as G, g1_context as X, g1b_union as U

def esc(c, L, q, u, cb, ds, delta, cap):
    docs = sorted(ds, key=lambda k: -ds[k])
    ctx, used = U.g_union(c, L, q, u, cb, ds)
    trig = len(docs) > 1 and ds[docs[1]] >= ds[docs[0]] - delta
    if trig: ctx = "\n".join(c.full[k][:cap] for k in docs[:2]) + "\n" + ctx
    ESC.append(trig)
    return ctx, used
ESC = []

def main():
    c = G.Corpus(); L = X.Lines(c)
    v2, cx = G.load(G.V2), G.load(G.CX); split = G.split_complex(cx)
    Qv, Qc = G.qemb("v2", [q["question"] for q in v2]), G.qemb("cx", [q["question"] for q in cx])
    out = {"tune_dev": {}}
    for d in (0.01, 0.02, 0.03, 0.05):
        for cap in (30000, 60000):
            ESC.clear()
            rc = X.evaluate(c, L, cx, Qc, 1024, {"E": lambda c, L, q, u, cb, ds, d=d, cap=cap: esc(c, L, q, u, cb, ds, d, cap)}, split)
            s = X.summarize(rc, ["E"], lambda r: r["split"] == "dev")["E"]; s["trigger_rate_all_cx"] = round(float(np.mean(ESC)), 2)
            out["tune_dev"][f"{d}_{cap}"] = s
    best = max(out["tune_dev"], key=lambda k: (out["tune_dev"][k]["seg_cov"], -out["tune_dev"][k]["tok_p50_est"], -out["tune_dev"][k]["tok_p90_est"]))
    d, cap = float(best.split("_")[0]), int(best.split("_")[1]); out["chosen"] = best
    pol = {"G_esc": lambda c, L, q, u, cb, ds: esc(c, L, q, u, cb, ds, d, cap)}
    ESC.clear(); rc = X.evaluate(c, L, cx, Qc, 1024, pol, split); trig_cx = ESC[:]
    ESC.clear(); rv = X.evaluate(c, L, v2, Qv, 1024, pol); trig_v2 = ESC[:]
    out["final"] = {s: X.summarize(rc, ["G_esc"], lambda r, s=s: r["split"] == s) for s in ("dev", "holdout")}
    out["final"]["v2"] = X.summarize(rv, ["G_esc"])
    out["final"]["trigger_rate"] = {"complex_answerable": round(float(np.mean(trig_cx)), 2), "v2": round(float(np.mean(trig_v2)), 2)}
    out["final"]["triggered_ids_cx"] = [r["id"] for r, t in zip(rc, trig_cx) if t]
    out["final"]["fails"] = [(r["id"], round(r["G_esc"]["seg"], 2)) for r in rc + rv if not r["G_esc"]["all"]]
    json.dump(out, open(os.path.join(G.HERE, "g1d_escalate.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
