r"""D6/A: cost / latency model [ƯT] for K1 + a Jev gate, same constants as D5/final/score_final.constraints (rubric 06).
Design S (speculate): Jev runs in parallel with pass 1 (both start at t0 = 0.2 s); if Jev flags the question, pass 2 starts at
t0 + tj (Jev latency) instead of after pass 1. Final answer = exactly K1's rule (pass 1 still decides), so Perf == K1.
Flagged but pass 1 fine (FP) -> the speculative pass 2 is wasted money (no latency change). Not flagged but triggered (FN) -> K1.
mode="skip": flagged questions skip pass 1 entirely (pass 1 aborted before first token, input NOT billed [ƯT]); shown = pass 2."""
import json, os, sys
import numpy as np
sys.path.insert(0, r"C:\LegalRAG\experiments\H2")
import rubric as RB  # noqa: E402
T0 = RB.T_VEC + 0.15
PJEV = 0.042e-6  # USD / input token (BRIEF)

def wall(ic, oc): return RB.wall(ic / 3, oc / 3)
def gcost(ic, oc): return ic / 3 * RB.PIN + oc / 3 * RB.POUT

def simulate(rows, flag, tj, jev_tok, mode="spec", out2_default=None, detail=False):
    """rows: data_dev6 rows; flag: {id: bool} (same for both samples); tj: Jev latency s (scalar or {id: s});
    jev_tok: Jev input tokens per question (scalar or {id: n}; 0 = no Jev). Returns per-sample mean usd, p50, p95, ttft50 (avg over 2 samples)."""
    o2 = [c["out_chars"] for r in rows for cs in r["K1_calls"] for c in cs if c["kind"] == "gen2"]
    o2d = out2_default or float(np.median(o2))
    res = []
    for s in (0, 1):
        usd, wl, tf = [], [], []
        for r in rows:
            q = r["q"]; c = RB.PEMB * len(q) / 3 + RB.PVEC
            calls = r["K1_calls"][s]; t = T0; f = t
            jt = jev_tok.get(r["id"], 0) if isinstance(jev_tok, dict) else jev_tok
            tjj = tj.get(r["id"], 1.0) if isinstance(tj, dict) else tj
            fl = flag.get(r["id"], False) and not r["gate"]
            if calls: c += jt * PJEV
            g1 = next((x for x in calls if x["kind"] == "gen"), None); g2 = next((x for x in calls if x["kind"] == "gen2"), None)
            if g1 is None: pass                                   # pre-LLM gate abstain
            elif not fl:                                          # K1 path
                for x in calls:
                    w = wall(x["in_chars"], x["out_chars"]); c += gcost(x["in_chars"], x["out_chars"]); f = t + w - 5.59 * x["out_chars"] / 3000; t += w
            elif mode == "spec":
                w1 = wall(g1["in_chars"], g1["out_chars"]); c += gcost(g1["in_chars"], g1["out_chars"]); e1 = T0 + w1
                if g2 is not None:                                # TP: pass 2 already running
                    w2 = wall(g2["in_chars"], g2["out_chars"]); c += gcost(g2["in_chars"], g2["out_chars"])
                    t = max(e1, T0 + tjj + w2); f = max(e1, T0 + tjj + w2 - 5.59 * g2["out_chars"] / 3000)
                else:                                             # FP: wasted speculative pass 2 (output ~ median gen2)
                    if not r["p2_same"]: c += gcost(r["p2_chars"], o2d)
                    t = e1; f = e1 - 5.59 * g1["out_chars"] / 3000
            else:  # skip: pass 2 only (for FP the out size of an unseen pass 2 = median)
                oc = g2["out_chars"] if g2 else o2d; ic = r["p2_chars"]
                w2 = wall(ic, oc); c += gcost(ic, oc); t = T0 + tjj + w2; f = t - 5.59 * oc / 3000
            usd.append(c); wl.append(t); tf.append(f)
        res.append((np.mean(usd), np.percentile(wl, 50), np.percentile(wl, 95), np.percentile(tf, 50), wl))
    if detail: return [x[4] for x in res]  # per-sample lists of per-question wall times (row order)
    return {k: round(float(np.mean([x[i] for x in res])), 5 if k == "usd" else 3) for i, k in enumerate(("usd", "p50", "p95", "ttft50"))}

if __name__ == "__main__":  # self-check: no flag, no Jev == score_final K1 numbers on holdout5 / dev6
    rows = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data_dev6.json"), encoding="utf-8"))
    h5 = [r for r in rows if r["set"] == "holdout5"]
    a = simulate(h5, {}, 1.0, 0); print("K1 h5", a); assert a == {"usd": 0.00288, "p50": 3.855, "p95": 7.246, "ttft50": 2.575}, a
    print("K1 dev6", simulate(rows, {}, 1.0, 0))
    for sub in (None, "holdout5"):
        R = rows if sub is None else h5
        orc = {r["id"]: any(r["trig"]) for r in R}
        print(sub or "dev6", "oracle spec tj=1.0 jev=800tok", simulate(R, orc, 1.0, 800), "| oracle skip", simulate(R, orc, 1.0, 800, "skip"))
