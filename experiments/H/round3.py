r"""Round 3 report on holdout2 (aggregates only): per config mean over 2 samples (rubric 06 §2 + R1-R4 of B_round2),
paired deltas vs base via protocol.py (t_det re-timed single-thread), per-category A/J. -> runs/round3.json
"""
import os, sys, json, math
from collections import defaultdict
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, r"C:\LegalRAG\scripts\eval")
import protocol as PR, rubric as RB, h_core as H, score as S

FZ = json.load(open(os.path.join(H.OUT, "FROZEN_round3.json"), encoding="utf-8"))["variants"]
NAMES = {"base": "r3+v3 (mốc)", "final": "M2-A-final", "finalc1": "M2-A-final+C1"}
SET = "holdout2"

def files(t): return [os.path.join(H.OUT, f"e06{t}_s{n}_M2_{SET}.jsonl") for n in (0, 1)]

def by_cat(gold, t):
    acc = defaultdict(lambda: defaultdict(list))
    for f in files(t):
        P = PR.load(f); J = json.load(open(f.replace(".jsonl", ".judge_sol.json")))
        for g in gold:
            p = P[g["id"]]; c = g.get("category", "")
            if not g["expected_context_refs"]:
                acc[c]["abstain_ok"].append(float(not p.get("cited_refs"))); continue
            s = S.score_item(g["expected_context_refs"], p["cited_refs"], p["retrieved_refs"], (10,))
            acc[c]["A"].append(s["cite_doc_art_cov"]); acc[c]["J"].append(J.get(g["id"], 0) / 2)
    return {c: {k: round(float(np.mean(v)), 3) for k, v in d.items()} | {"n": len(next(iter(d.values()))) // 2} for c, d in acc.items()}

def main():
    gold = H.load_set(SET); out = {"configs": {}, "paired_vs_base": {}, "by_cat": {}}
    tdet = {t: PR.retime(gold, FZ[NAMES[t]]["cfg"]) for t in NAMES}
    conf = {t: PR.config(gold, files(t), tdet[t]) for t in NAMES}
    for t in NAMES:
        rows = [RB.rubric(f"e06{t}_s{n}", "M2", SET) for n in (0, 1)]
        m = lambda k: round(float(np.mean([r[k] for r in rows])), 3)
        c = conf[t]
        out["configs"][t] = {"name": NAMES[t], **{k: m(k) for k in ("A", "B", "R", "U_unans", "false_abs", "J", "usd_q", "T_p50", "T_p90")},
                             "Perf": round(float(np.mean(c["perf_s"])), 3), "Cost": round(float(np.mean(c["cost_s"])), 3),
                             "Time": round(float(np.mean(c["time_s"])), 3), "Total": round(float(np.mean(c["total_s"])), 3),
                             "Total_samples": [round(x, 3) for x in c["total_s"]], "t_det_ms_p50_retimed": round(float(np.median(list(tdet[t].values()))), 1)}
        out["by_cat"][t] = by_cat(gold, t)
    b = conf["base"]
    for t in ("final", "finalc1"):
        p = PR.paired(b, conf[t]); out["paired_vs_base"][t] = p
        # R1: Cost/Time gains only count if dPerf >= -2 SE, otherwise use base Cost/Time
        ok = p["dPerf"] >= -2 * p["se_Perf"]
        cc = out["configs"][t]; bc = out["configs"]["base"]
        cc["R1_pass"] = ok
        cc["Total_fixed"] = cc["Total"] if ok else round(0.5 * cc["Perf"] + 0.25 * bc["Cost"] + 0.25 * bc["Time"], 3)
    out["configs"]["base"]["Total_fixed"] = out["configs"]["base"]["Total"]
    out["paired_final_vs_c1"] = PR.paired(conf["final"], conf["finalc1"])
    # SE of a config's absolute Total (for "Total - 2SE >= 8"): per-question Perf SE (answerable + unanswerable) + sample spread
    for t in NAMES:
        mq = conf[t]["mean_q"]; a = np.array([v for k, v in mq.values() if k == "a"]); u = np.array([v for k, v in mq.values() if k == "u"])
        se_perf = math.sqrt(a.var(ddof=1) / len(a) + (u.var(ddof=1) / len(u) if len(u) > 1 else 0))
        out["configs"][t]["se_Total_abs"] = round(0.5 * se_perf, 3)
    json.dump(out, open(os.path.join(H.OUT, "round3.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
