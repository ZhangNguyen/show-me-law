r"""Debate 3 / A round 2: paired comparison over LLM resamples (NONCE 0/1/2) on DEV, judge sol.
For each config C and sample n: delta = rubric(C, n) - rubric(r3, n) (same NONCE = same sampling noise source).
Reports mean +- sd over the 3 samples, plus per-question paired SE of A and J pooled over samples (Miller 2411.00640).
Run: python d3_paired.py  -> runs/d3_paired.json
"""
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, r"C:\LegalRAG\scripts\eval")
import rubric as RB, h_core as H, score as S

BASE = "e06v3r3n"
CONFIGS = {"I1 (+v3)": "e06v3a_n", "I1+I2+I3 (+v3)": "e06v3b_n"}
KEYS = ("Total", "Perf", "Cost", "Time", "A", "B", "J")

def per_q(tag):
    G = {g["id"]: g for g in H.load_set("dev")}
    P = {p["id"]: p for p in map(json.loads, open(os.path.join(H.OUT, f"{tag}_M2_dev.jsonl"), encoding="utf-8"))}
    J = json.load(open(os.path.join(H.OUT, f"{tag}_M2_dev.judge_sol.json")))
    out = {}
    for i, g in G.items():
        if not g["expected_context_refs"]: continue
        s = S.score_item(g["expected_context_refs"], P[i]["cited_refs"], P[i]["retrieved_refs"], (10,))
        out[i] = (s["cite_doc_art_cov"], J.get(i, 0) / 2)
    return out

def main():
    res = {"base": {n: {k: RB.rubric(BASE + str(n), "M2", "dev")[k] for k in KEYS} for n in range(3)}}
    for name, pre in CONFIGS.items():
        rows = [{k: RB.rubric(pre + str(n), "M2", "dev")[k] for k in KEYS} for n in range(3)]
        d = {k: [rows[n][k] - res["base"][n][k] for n in range(3)] for k in KEYS}
        qa, qj = [], []
        for n in range(3):
            b, c = per_q(BASE + str(n)), per_q(pre + str(n))
            qa += [c[i][0] - b[i][0] for i in b]; qj += [c[i][1] - b[i][1] for i in b]
        res[name] = {"abs_mean": {k: round(float(np.mean([r[k] for r in rows])), 3) for k in KEYS},
                     "abs_sd": {k: round(float(np.std([r[k] for r in rows], ddof=1)), 3) for k in KEYS},
                     "delta_mean": {k: round(float(np.mean(v)), 3) for k, v in d.items()},
                     "delta_sd": {k: round(float(np.std(v, ddof=1)), 3) for k, v in d.items()},
                     "perq_A_delta_mean_se": [round(float(np.mean(qa)), 4), round(float(np.std(qa, ddof=1) / np.sqrt(len(qa))), 4)],
                     "perq_J_delta_mean_se": [round(float(np.mean(qj)), 4), round(float(np.std(qj, ddof=1) / np.sqrt(len(qj))), 4)]}
    res["base_mean"] = {k: round(float(np.mean([res["base"][n][k] for n in range(3)])), 3) for k in KEYS}
    res["base_sd"] = {k: round(float(np.std([res["base"][n][k] for n in range(3)], ddof=1)), 3) for k in KEYS}
    json.dump(res, open(os.path.join(H.OUT, "d3_paired.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
