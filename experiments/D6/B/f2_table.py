r"""Oracle table: per question Perf of K1 vs F2 (pass 2 forced on every LLM question, final = pass 2 if kept else pass 1),
mean of 2 samples, sol judge. Δ_q = F2 - K1 = what a 'switch to early pass 2 when flagged' rule earns on question q.
  python f2_table.py [sets...]   (default holdout4 holdout5) -> f2_table.json"""
import os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "k1"))
sys.path.insert(0, r"C:\LegalRAG\experiments\H2"); sys.path.insert(0, r"C:\LegalRAG\scripts\eval")
import final_core as F
import judge, protocol as PR
RUNS = os.path.join(HERE, "k1", "runs")

def perq(cfg, s):
    gold = F.H.load_set(s); acc = {}
    for n in (0, 1):
        f = os.path.join(RUNS, f"{cfg}_s{n}_{s}.jsonl"); jf = f.replace(".jsonl", ".judge_sol.json")
        if not os.path.exists(jf): _, miss = judge.judge_file(f, workers=3); assert not miss, miss
        pq = PR.per_question(gold, PR.load(f), json.load(open(jf)))
        recs = PR.load(f)
        for i, (k, v) in pq.items():
            a = acc.setdefault(i, {"kind": k, "perf": 0.0, "pass2": 0, "abstain": 0}); a["perf"] += v / 2
            a["pass2"] += bool(recs[i].get("pass2")); a["abstain"] += bool(recs[i].get("abstain"))
    return acc

def main(sets):
    T = {}
    for s in sets:
        K, G = perq("K1", s), perq("F2", s)
        for i in K: T[i] = {"set": s, "kind": K[i]["kind"], "K1": round(K[i]["perf"], 4), "F2": round(G[i]["perf"], 4),
                             "d": round(G[i]["perf"] - K[i]["perf"], 4), "k1_pass2": K[i]["pass2"], "f2_pass2": G[i]["pass2"]}
    json.dump(T, open(os.path.join(HERE, "f2_table.json"), "w", encoding="utf-8"), indent=0)
    na = sum(t["kind"] == "a" for t in T.values()); nu = len(T) - na
    w = lambda t: 1 / (na if t["kind"] == "a" else nu)
    new = [t for t in T.values() if t["f2_pass2"] and not t["k1_pass2"]]
    d_all = sum(t["d"] * w(t) for t in T.values()); d_or = sum(max(0, t["d"]) * w(t) for t in T.values())
    print(f"n={len(T)} (a {na}, u {nu}); questions with a NEW pass 2: {len(new)}")
    print(f"always switch dPerf = {d_all:+.3f}; oracle switch (only where it helps) = {d_or:+.3f}")
    print("better:", sum(t["d"] > 1e-9 for t in T.values()), "worse:", sum(t["d"] < -1e-9 for t in T.values()),
          "| unanswerable worse:", sum(t["d"] < -1e-9 and t["kind"] == "u" for t in T.values()))
    for s in sets:
        S = [t for t in T.values() if t["set"] == s]; sa = sum(t["kind"] == "a" for t in S); su = len(S) - sa
        print(s, "always", round(sum(t["d"] / (sa if t["kind"] == "a" else su) for t in S), 3), "oracle", round(sum(max(0, t["d"]) / (sa if t["kind"] == "a" else su) for t in S), 3))

if __name__ == "__main__":
    main(sys.argv[1:] or ["holdout4", "holdout5"])
