"""0 LLM: noise floor for paired ΔPerf. Per-question SD of the paired difference from existing 2-sample comparisons ->
SE and the 2SE threshold (minimum detectable effect) for a blind set of n answerable questions. Also null = s0 vs s1 of one config."""
import os, sys, json, math
import numpy as np
sys.path.insert(0, r"C:\LegalRAG\experiments\H2"); HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import protocol as PR, common
CX = r"C:\LegalRAG\experiments\H\runs\complex"; HR = r"C:\LegalRAG\experiments\H\runs"
cases = {
 "h4: M2-AD vs base (2+2 mẫu)": ("holdout4", [CX + rf"\h4base_s{n}_holdout4.jsonl" for n in (0, 1)], [CX + rf"\h4AD_s{n}_holdout4.jsonl" for n in (0, 1)]),
 "h4: base s1 vs base s0 (null, 1+1)": ("holdout4", [CX + r"\h4base_s0_holdout4.jsonl"], [CX + r"\h4base_s1_holdout4.jsonl"]),
 "h3: M4f vs M2-A-final 0.6b (2+2)": ("holdout3", [HR + rf"\e06final_s{n}_M2_holdout3.jsonl" for n in (0, 1)], [HR + rf"\e06m4f_s{n}_M2_holdout3.jsonl" for n in (0, 1)]),
 "h3: final s1 vs s0 (null, 1+1)": ("holdout3", [HR + r"\e06final_s0_M2_holdout3.jsonl"], [HR + r"\e06final_s1_M2_holdout3.jsonl"]),
}
for name, (s, b, c) in cases.items():
    g = common.load_set(s); cb, cc = PR.config(g, b), PR.config(g, c); p = PR.paired(cb, cc)
    ids = [i for i in cb["mean_q"] if cb["mean_q"][i][0] == "a"]; d = np.array([cc["mean_q"][i][1] - cb["mean_q"][i][1] for i in ids])
    sd = d.std(ddof=1)
    print(f"{name:40s} dPerf {p['dPerf']:+.3f} ± {p['se_Perf']:.3f}  SD/q {sd:.2f}  changed {p['q_changed_ans']}/{len(ids)}  "
          f"MDE(2SE) n=75: {2*sd/math.sqrt(75):.2f}  n=150: {2*sd/math.sqrt(150):.2f}")
