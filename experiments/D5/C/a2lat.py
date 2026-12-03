"""[ƯT] A2 vs base on holdout3+holdout4: TTFT p50 / wall p50,p95 / USD by the rubric-06 model, from A's rows (changed questions)
and C's base records (unchanged questions, identical prompts)."""
import sys, json
import numpy as np
sys.path.insert(0, r"C:\LegalRAG\experiments\H2"); sys.path.insert(0, "."); import rubric as RB, common
rows = {r["id"]: r for r in json.load(open(r"C:\LegalRAG\experiments\D5\A\runs\A2s0_h34.json", encoding="utf-8"))["per_sample"][0]["rows"]}
base = {**common.load_run("runs/base_s0_holdout3.jsonl"), **common.load_run("runs/base_s0_holdout4.jsonl")}
def m(arm):
    T, F, U = [], [], []
    for i, b in base.items():
        if i in rows: inc, out = rows[i]["in_" + arm], rows[i]["out_" + arm]
        else: inc, out = sum(c["in_chars"] for c in b["calls"]), sum(c["out_chars"] for c in b["calls"])
        t0 = RB.T_VEC + 0.15
        if inc: a, o = inc / 3, out / 3; T.append(t0 + RB.wall(a, o)); F.append(t0 + RB.wall(a, o) - 5.59 * o / 1000); U.append(a * RB.PIN + o * RB.POUT + RB.PVEC)
        else: T.append(t0); F.append(t0); U.append(RB.PVEC)
    return np.percentile(F, 50), np.percentile(T, 50), np.percentile(T, 95), np.mean(U)
for arm in ("b", "c"):
    f, t50, t95, u = m(arm); print(f"{'base' if arm == 'b' else 'A2'}: TTFT p50 {f:.3f} s | wall p50 {t50:.2f} p95 {t95:.2f} | USD {u:.5f}")
