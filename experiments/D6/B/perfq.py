r"""Per-question K1 Perf contribution on dev6 (mean of 2 samples), from the cached runs + sol judge files (0 LLM)."""
import os, sys, json
sys.path.insert(0, r"C:\LegalRAG\experiments\H2"); sys.path.insert(0, r"C:\LegalRAG\scripts\eval")
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "k1"))
import final_core as F
import protocol as PR
def perfq(cfg="K1", runs=os.path.join(HERE, "k1", "runs")):
    out = {}
    for s in ("dev5", "holdout5"):
        gold = F.H.load_set(s); acc = {}
        for n in (0, 1):
            f = os.path.join(runs, f"{cfg}_s{n}_{s}.jsonl")
            pq = PR.per_question(gold, PR.load(f), json.load(open(f.replace(".jsonl", ".judge_sol.json"))))
            for i, (k, v) in pq.items(): acc.setdefault(i, [k, 0.0]); acc[i][1] += v / 2
        out.update({i: tuple(v) for i, v in acc.items()})
    return out
if __name__ == "__main__":
    P = perfq(); rows = {r["id"]: r for r in json.load(open(os.path.join(HERE, "diag_dev6.json"), encoding="utf-8"))}
    A = [i for i in P if P[i][0] == "a"]; na = len(A); from collections import defaultdict; g = defaultdict(lambda: [0, 0.0])
    for i in A:
        r = rows[i]; key = "docmiss" if r["miss_doc"] else "suff1" if r["suff1"] else "doc_ok_seg_miss"
        g[key][0] += 1; g[key][1] += 10 - P[i][1]
    print("Perf_a K1 dev6 =", round(sum(P[i][1] for i in A) / na, 3), "n_a", na)
    for k, (n, l) in g.items(): print(k, n, "ceiling dPerf if fixed to 10 =", round(l / na, 3))
