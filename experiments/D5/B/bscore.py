"""Judge (sol, via H2/judge.py with OUR llm cache, 3 threads) + rubric 06 via H2/protocol.py, per subset then pooled on dev5.
Usage: bscore.py <base_tag> <cand_tag> [<cand_tag> ...]   files: runs/<tag>_s{0,1}_<subset>.jsonl
Also prints hard constraints [ƯT] (rubric 06 cost/latency model): USD/q, wall p50/p95, first-char p50."""
import os, sys, json, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import judge, protocol as PR, rubric as RB
H = C.H

def files(tag, sub): return [os.path.join(C.RUNS, f"{tag}_s{n}_{sub}.jsonl") for n in (0, 1)]

def ensure_judged(tag):
    for sub in C.SUBSETS:
        for f in files(tag, sub):
            if not os.path.exists(f.replace(".jsonl", ".judge_sol.json")):
                _, miss = judge.judge_file(f, workers=3); assert not miss, (f, miss)

def pooled(tag):
    """dev5 = concatenation of the subset files (judged per subset, so holdout4 judge batches equal the original ones)"""
    out = []
    for n in (0, 1):
        p = os.path.join(C.RUNS, f"{tag}_s{n}_dev5.jsonl"); J = {}
        with open(p, "w", encoding="utf-8") as f:
            for sub in C.SUBSETS:
                src = files(tag, sub)[n]; f.write(open(src, encoding="utf-8").read())
                J.update(json.load(open(src.replace(".jsonl", ".judge_sol.json"))))
        json.dump(J, open(p.replace(".jsonl", ".judge_sol.json"), "w"), indent=0); out.append(p)
    return out

def constraints(fs, gold):
    G = {g["id"]: g for g in gold}; res = []
    for f in fs:
        usd, wall, ttft = [], [], []
        for x in map(json.loads, open(f, encoding="utf-8")):
            c = RB.PEMB * len(G[x["id"]]["question"]) / 3 + RB.PVEC; t = RB.T_VEC + 0.15; tf = t; pend = 0.0
            for call in x.get("calls", []):
                a, o = call["in_chars"] / 3, call["out_chars"] / 3; c += a * RB.PIN + o * RB.POUT  # every call is paid
                w = RB.wall(a, o)
                if call.get("par"):  # overlaps the next call: planner || gen 1, or gen 1 cancelled once the planner triggers
                    if call["kind"] == "plan": pend = t + w
                    continue
                if call["kind"] in ("gen", "gen2"):  # first visible char = first char of the final answer call, not before the planner ends
                    tf = max(t + w - 5.59 * o / 1000, pend)
                t = max(t + w, pend)
            usd.append(c); wall.append(t); ttft.append(tf)
        res.append({"usd": np.mean(usd), "p50": np.percentile(wall, 50), "p90": np.percentile(wall, 90), "p95": np.percentile(wall, 95), "ttft50": np.percentile(ttft, 50)})
    return {k: round(float(np.mean([r[k] for r in res])), 4 if k == "usd" else 2) for k in res[0]}

def report(base, cands, subsets=("dev5",) + C.SUBSETS):
    for t in [base] + cands: ensure_judged(t)
    pooled_f = {t: pooled(t) for t in [base] + cands}
    rows = []
    for sub in subsets:
        gold = H.load_set(sub); fb = pooled_f[base] if sub == "dev5" else files(base, sub)
        b = PR.config(gold, fb)
        for t in cands:
            fc = pooled_f[t] if sub == "dev5" else files(t, sub); c = PR.config(gold, fc); p = PR.paired(b, c)
            rows.append({"set": sub, "cand": t, "Perf_base": round(float(np.mean(b["perf_s"])), 3), "Perf_cand": round(float(np.mean(c["perf_s"])), 3),
                         "dPerf": p["dPerf"], "se": p["se_Perf"], "verdict": p["verdict_Perf"], "q_changed": p["q_changed_ans"] + p["q_changed_unans"],
                         "Total_base": round(float(np.mean(b["total_s"])), 3), "Total_cand": round(float(np.mean(c["total_s"])), 3), "dTotal": p["dTotal"], "se_Total": p["se_Total"],
                         "hard_base": constraints(fb, gold), "hard_cand": constraints(fc, gold)})
        if not cands:
            rows.append({"set": sub, "base": base, "Perf": round(float(np.mean(b["perf_s"])), 3), "Perf_s": [round(v, 3) for v in b["perf_s"]],
                         "Total": round(float(np.mean(b["total_s"])), 3), "hard": constraints(fb, gold)})
    return rows

if __name__ == "__main__":
    rows = report(sys.argv[1], sys.argv[2:])
    name = "_".join(sys.argv[1:])
    json.dump(rows, open(os.path.join(C.RUNS, f"score_{name}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in rows: print(json.dumps(r, ensure_ascii=False))
