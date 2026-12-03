r"""Rule 'S-J60 + switch': on h4+h5, questions flagged by A's Jev (miss_en >= tau) take the F2 outcome (pass 2 shown if kept),
others stay K1. Perf from f2_table.json (paired, per-question); flags only exist for A's sample (all K1-trig + 60 random non-trig),
so non-trig questions are re-weighted by (#non-trig)/(#sampled non-trig) [ƯT]. Cost/latency: a_model-style [ƯT].
  python f2_switch.py"""
import os, sys, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); A_DIR = os.path.join(HERE, "..", "A")
sys.path.insert(0, r"C:\LegalRAG\experiments\H2"); import rubric as RB  # noqa
T = json.load(open(os.path.join(HERE, "f2_table.json")))
A = {}
for f in ("jev_out_test.json", "jev_out_calib.json", "jev_out_calibA.json", "jev_out_pilot.json"):
    A.update({k: v for k, v in json.load(open(os.path.join(A_DIR, f))).items() if "miss_en" in v})
D = {r["id"]: r for r in json.load(open(os.path.join(A_DIR, "data_dev6.json"), encoding="utf-8")) if r["set"] in ("holdout4", "holdout5")}
F2 = {}
for s in ("holdout4", "holdout5"):
    for n in (0, 1):
        for l in open(os.path.join(HERE, "k1", "runs", f"F2_s{n}_{s}.jsonl"), encoding="utf-8"):
            r = json.loads(l); F2.setdefault(r["id"], [None, None])[n] = r

def perf(tau):
    ids = [i for i in T if not D[i]["gate"]]
    trig = [i for i in ids if any(D[i]["trig"])]; non = [i for i in ids if not any(D[i]["trig"])]
    samp_non = [i for i in non if i in A]; w_non = len(non) / max(1, len(samp_non))
    assert all(i in A for i in trig)
    na = sum(T[i]["kind"] == "a" for i in T); nu = len(T) - na
    contrib = {"a": [], "u": []}
    for i in trig + samp_non:
        w = 1.0 if i in trig else w_non
        d = T[i]["d"] if A[i]["miss_en"] >= tau else 0.0
        contrib[T[i]["kind"]].append((d, w))
    out = 0.0; var = 0.0
    for k, nk in (("a", na), ("u", nu)):
        L = contrib[k]
        if not L: continue
        out += sum(d * w for d, w in L) / nk
        x = np.array([d * w for d, w in L]); var += (len(x) * x.var(ddof=1) / nk ** 2) if len(x) > 1 else 0  # approx SE of weighted sum
    nflag = sum(A[i]["miss_en"] >= tau for i in trig + samp_non)
    return round(out, 3), round(math.sqrt(var), 3), nflag, len(trig) + len(samp_non)

def lat(tau, o2d=250.0):
    """per sample: flagged & shown g2 -> first char = T0 + tj + prefill/stream of pass 2; cost = g1 + g2 (+ Jev)."""
    T0 = RB.T_VEC + 0.15; res = []
    for n in (0, 1):
        usd, wl, tf = [], [], []
        for i, row in D.items():
            if i not in A and not any(row["trig"]): continue  # sample only (cost/latency on the sampled set, unweighted)
            r = F2[i][n]; calls = r["calls"]; c = RB.PEMB * len(row["q"]) / 3 + RB.PVEC
            if not calls: usd.append(c); wl.append(T0); tf.append(T0); continue
            c += A[i].get("_tok", 1300) * 0.042e-6
            fl = A[i]["miss_en"] >= tau
            g1 = next(x for x in calls if x["kind"] == "gen"); g2 = next((x for x in calls if x["kind"] == "gen2"), None)
            w = lambda x: RB.wall(x["in_chars"] / 3, x["out_chars"] / 3); gc = lambda x: x["in_chars"] / 3 * RB.PIN + x["out_chars"] / 3 * RB.POUT
            k1 = D[i]["K1_calls"][n]
            if not fl or g2 is None:  # K1 path (K1 record's calls)
                t = T0; f = t
                for x in k1: c += gc(x); f = t + w(x) - 5.59 * x["out_chars"] / 3000; t += w(x)
            else:
                tj = A[i]["_lat"] or 1.0; e1 = T0 + w(g1); e2 = T0 + tj + w(g2); c += gc(g1) + gc(g2)
                shown2 = r["answer"] != r.get("pass1_answer")
                t = max(e1, e2); f = (e2 - 5.59 * g2["out_chars"] / 3000) if shown2 else max(e2, e1 - 5.59 * g1["out_chars"] / 3000)
            usd.append(c); wl.append(t); tf.append(f)
        res.append((np.mean(usd), np.percentile(wl, 50), np.percentile(wl, 95), np.percentile(tf, 50)))
    return {k: round(float(np.mean([x[j] for x in res])), 5 if k == "usd" else 3) for j, k in enumerate(("usd", "p50", "p95", "ttft50"))}

if __name__ == "__main__":
    print("sample-based (A-sampled h4+h5), cost/latency unweighted on the sample [ƯT]")
    print("tau=1.01 (= K1 answers)", perf(1.01), lat(1.01))
    for tau in (0.5, 0.6, 0.7, 0.8):
        print(f"tau={tau}: dPerf, se~, n_flag, n_sample =", perf(tau), lat(tau))
