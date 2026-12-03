"""Round-2 scoring (B): judge (sol, our cache, 3 threads) + H2 protocol paired Perf on a pooled set, split by answerable /
unanswerable and by changed / unchanged question, + hard constraints [ƯT] (bscore.constraints) incl. relative first-char rule.
Usage: score2.py <pool: dev5|h34> <base_tag> <cand_tag> [...]   files runs/<tag>_s{0,1}_<subset>.jsonl"""
import os, sys, json, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, bscore as BS
import judge, protocol as PR
H = C.H
H.SETS["h34"] = ["holdout3_blind.jsonl", "holdout4_blind.jsonl"]
POOL = {"dev5": C.SUBSETS, "h34": ("holdout3", "holdout4")}

def pooled(tag, pool):
    fs = []
    for n in (0, 1):
        p = os.path.join(C.RUNS, f"{tag}_s{n}_{pool}.jsonl"); J = {}
        with open(p, "w", encoding="utf-8") as f:
            for sub in POOL[pool]:
                src = os.path.join(C.RUNS, f"{tag}_s{n}_{sub}.jsonl")
                if not os.path.exists(src.replace(".jsonl", ".judge_sol.json")):
                    _, miss = judge.judge_file(src, workers=3); assert not miss, (src, miss)
                f.write(open(src, encoding="utf-8").read()); J.update(json.load(open(src.replace(".jsonl", ".judge_sol.json"))))
        json.dump(J, open(p.replace(".jsonl", ".judge_sol.json"), "w"), indent=0); fs.append(p)
    return fs

sig = lambda r: json.dumps([r.get("answer"), r.get("cited_refs"), r.get("abstain"), r.get("retrieved_refs")], sort_keys=True, ensure_ascii=False)

def compare(pool, bt, ct):
    gold = H.load_set(pool); fb, fc = pooled(bt, pool), pooled(ct, pool)
    b, c = PR.config(gold, fb), PR.config(gold, fc); p = PR.paired(b, c)
    B = [PR.load(f) for f in fb]; Cc = [PR.load(f) for f in fc]
    changed = {i for i in b["mean_q"] if any(sig(B[n][i]) != sig(Cc[n][i]) for n in (0, 1))}
    na = sum(1 for i in b["mean_q"] if b["mean_q"][i][0] == "a"); nu = len(b["mean_q"]) - na
    part = lambda ids, k, n: sum(c["mean_q"][i][1] - b["mean_q"][i][1] for i in ids if b["mean_q"][i][0] == k) / max(1, n)
    d_ch = part(changed, "a", na) + part(changed, "u", nu); d_un = part(set(b["mean_q"]) - changed, "a", na) + part(set(b["mean_q"]) - changed, "u", nu)
    worse = sorted(i for i in changed if c["mean_q"][i][1] < b["mean_q"][i][1] - 1e-9)
    hb, hc = BS.constraints(fb, gold), BS.constraints(fc, gold)
    hard_ok = hc["usd"] <= 0.003 and hc["p50"] <= 5 and hc["p95"] <= 10 and hc["ttft50"] <= hb["ttft50"] + 0.10
    return {"pool": pool, "base": bt, "cand": ct, "Perf_b": round(float(np.mean(b["perf_s"])), 3), "Perf_c": round(float(np.mean(c["perf_s"])), 3),
            "dPerf": p["dPerf"], "se": p["se_Perf"], "verdict": p["verdict_Perf"], "dPerf_ans": p["dPerf_answerable"], "dPerf_unans": p["dPerf_unans"],
            "n_changed": len(changed), "dPerf_changed": round(d_ch, 3), "dPerf_unchanged(judge rebatch)": round(d_un, 3), "worse_q": worse,
            "dTotal": p["dTotal"], "se_Total": p["se_Total"], "hard_b": hb, "hard_c": hc, "hard_ok(relative ttft)": hard_ok,
            "pass2_rate": round(np.mean([bool(r.get("pass2")) for P in Cc for r in P.values()]), 3)}

if __name__ == "__main__":
    pool, bt = sys.argv[1], sys.argv[2]; rows = [compare(pool, bt, ct) for ct in sys.argv[3:]]
    out = os.path.join(C.RUNS, f"score2_{pool}_{bt}_{'_'.join(sys.argv[3:])}.json")
    json.dump(rows, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in rows: print(json.dumps(r, ensure_ascii=False))
