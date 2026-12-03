r"""C round 2: independent check of A's design S (speculative pass 2 when Jev `miss_en` >= tau) under the new cap 0.005.
Reads A's files read-only (data_dev6.json, jev_out_test.json, a_model.simulate); 0 Jev, 0 LLM.
p95/p50/ttft need only the flags of TRIGGERED questions (an FP changes cost, not latency), and all h4+h5 triggered questions
are in A's test sample -> p95 is exact on h4+h5; cost uses the FP rate of the 60 random negatives (extrapolated).
Adds: paired bootstrap (questions resampled, same draw for K1 and S) of dp95, per subset; per-sample trigger disagreement."""
import os, sys, json
import numpy as np
sys.dont_write_bytecode = True
A = r"C:\LegalRAG\experiments\D6\A"; sys.path.insert(0, A)
import a_model as M
rows = json.load(open(os.path.join(A, "data_dev6.json"), encoding="utf-8"))
O = json.load(open(os.path.join(A, "jev_out_test.json"), encoding="utf-8"))

def run(R, tau, B=2000, seed=0):
    test = [r for r in R if r["id"] in O]; neg_t = [r for r in test if not any(r["trig"]) and not r["gate"]]
    fpr = np.mean([O[r["id"]]["miss_en"] >= tau for r in neg_t]) if neg_t else 0.0
    flag = {r["id"]: (O[r["id"]]["miss_en"] >= tau) if r["id"] in O else False for r in R}
    miss_pos = [r["id"] for r in R if any(r["trig"]) and r["id"] not in O]
    assert not miss_pos, miss_pos  # every triggered question has a Jev score -> latency exact
    k1, s = M.simulate(R, {}, 0.85, 0), M.simulate(R, flag, 0.85, 1400)
    # cost of FPs among negatives without a Jev score: add fpr * wasted pass-2 cost for them [ƯT]
    o2 = float(np.median([c["out_chars"] for r in rows for cs in r["K1_calls"] for c in cs if c["kind"] == "gen2"]))
    unk = [r for r in R if r["id"] not in O and not r["gate"] and not r["p2_same"]]
    extra = sum(fpr * M.gcost(r["p2_chars"], o2) for r in unk) / len(R)
    # paired bootstrap of p95 difference (per sample, averaged), questions resampled
    rng = np.random.default_rng(seed); n = len(R); d = []
    W = {}
    for name, fl in (("k1", {}), ("s", flag)):
        W[name] = [[M.simulate([r], fl, 0.85, 0)["p95"] for r in R]]  # single-row simulate gives that row's wall avg over 2 samples
    wk, ws = np.array(W["k1"][0]), np.array(W["s"][0])
    for _ in range(B):
        idx = rng.integers(0, n, n); d.append(np.percentile(ws[idx], 95) - np.percentile(wk[idx], 95))
    trig_any = sum(any(r["trig"]) for r in R); trig_both = sum(all(r["trig"]) for r in R)
    tp = sum(flag[r["id"]] for r in R if any(r["trig"]))
    return {"n": n, "tau": tau, "trig_any": trig_any, "trig_both": trig_both, "TP_flagged": tp, "fpr_test_neg": round(float(fpr), 3),
            "K1": k1, "S": {**s, "usd": round(s["usd"] + extra, 5)}, "dp95_point": round(s["p95"] - k1["p95"], 3),
            "dp95_boot_mean_wallavg": round(float(np.mean(d)), 3), "dp95_ci95": [round(float(np.percentile(d, 2.5)), 3), round(float(np.percentile(d, 97.5)), 3)],
            "P(dp95<-0.5)": round(float(np.mean(np.array(d) < -0.5)), 3)}

if __name__ == "__main__":
    out = []
    for name, sel in (("h4+h5", ("holdout4", "holdout5")), ("holdout4", ("holdout4",)), ("holdout5", ("holdout5",))):
        R = [r for r in rows if r["set"] in sel]
        for tau in (0.5, 0.7, 0.8, 0.9):
            x = run(R, tau); x["subset"] = name; out.append(x); print(json.dumps(x, ensure_ascii=False))
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "runs", "audit_S.json"), "w"), indent=1)
