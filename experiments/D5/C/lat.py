"""[ƯT] latency/cost per rubric 06 model (H2/rubric.py constants): T = t_vec + embed 0.15 + Σ wall(in,out); TTFT = T - 5.59*out_k.
Hard limits (BRIEF): USD/q <= 0.003, p50 <= 5 s, p95 <= 10 s, TTFT p50 <= 2.5 s. Usage: lat.py run.jsonl [...]"""
import sys, json
import numpy as np
sys.path.insert(0, r"C:\LegalRAG\experiments\H2"); import rubric as RB
for f in sys.argv[1:]:
    T, F, C, O = [], [], [], []
    for l in open(f, encoding="utf-8"):
        r = json.loads(l); t = RB.T_VEC + 0.15; tf = t; c = RB.PVEC
        for k in r.get("calls", []):
            i, o = k["in_chars"] / 3, k["out_chars"] / 3; t += RB.wall(i, o); tf += RB.wall(i, o) - 5.59 * o / 1000; c += i * RB.PIN + o * RB.POUT; O.append(o)
        T.append(t); F.append(tf); C.append(c)
    print(f.split("/")[-1], f"T p50 {np.percentile(T,50):.2f} p95 {np.percentile(T,95):.2f} | TTFT p50 {np.percentile(F,50):.2f} | out_tok mean {np.mean(O):.0f} | USD {np.mean(C):.5f}")
