r"""Score final runs: judge gpt-6.1-sol (experiments/H2/judge.py, batches of 6, our cache, 3 threads) + rubric 06 Perf paired per
question (H2/protocol.py, 2 samples) + hard constraints [ƯT] (rubric 06 cost/latency model).
  python score_final.py <set> <base_cfg> <cand_cfg> [<cand_cfg> ...] [--pool dev4,holdout3,holdout4] [--final]
--pool: <set> is the concatenation of per-subset runs (each judged on its own, as in rounds 1-2). holdout5 needs --final.
Reports per candidate: dPerf ± SE + verdict (|d| > 2SE), answerable / unanswerable parts, questions with vs without a second
pass, changed / worse questions, dTotal, and constraints: USD <= 0.003, wall p50 <= 5 s, p95 <= 10 s, first char p50 <= base + 0.10 s."""
import os, sys, json, argparse
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import final_core as F
sys.path.append(r"C:\LegalRAG\experiments\H2"); sys.path.append(r"C:\LegalRAG\scripts\eval")
import judge, protocol as PR, rubric as RB  # noqa: E402  (judge/protocol use sys.modules llm = final/llm.py, h_core = H)
assert judge.llm is F.llm
H = F.H; RUNS = os.path.join(HERE, "runs")

def files(cfg, s): return [os.path.join(RUNS, f"{cfg}_s{n}_{s}.jsonl") for n in (0, 1)]

def judged(cfg, s, pool):
    """judge per (sub)set; with a pool write the concatenated run + judge files for <set>"""
    for sub in pool or [s]:
        for f in files(cfg, sub):
            if not os.path.exists(f.replace(".jsonl", ".judge_sol.json")):
                _, miss = judge.judge_file(f, workers=3); assert not miss, (f, miss)
    if not pool: return files(cfg, s)
    out = []
    for n in (0, 1):
        p = files(cfg, s)[n]; J = {}
        with open(p, "w", encoding="utf-8") as fo:
            for sub in pool:
                src = files(cfg, sub)[n]; fo.write(open(src, encoding="utf-8").read()); J.update(json.load(open(src.replace(".jsonl", ".judge_sol.json"))))
        json.dump(J, open(p.replace(".jsonl", ".judge_sol.json"), "w"), indent=0); out.append(p)
    return out

def constraints(fs, gold):
    G = {g["id"]: g for g in gold}; res = []
    for f in fs:
        usd, wall, ttft = [], [], []
        for x in map(json.loads, open(f, encoding="utf-8")):
            c = RB.PEMB * len(G[x["id"]]["question"]) / 3 + RB.PVEC; t = RB.T_VEC + 0.15; tf = t  # Vectorize 0.05 s + embed 0.15 s [ƯT]
            for call in x.get("calls", []):
                a, o = call["in_chars"] / 3, call["out_chars"] / 3; c += a * RB.PIN + o * RB.POUT; w = RB.wall(a, o)
                tf = t + w - 5.59 * o / 1000; t += w  # first visible char = first token of the LAST (shown) generation
            usd.append(c); wall.append(t); ttft.append(tf)
        res.append({"usd": np.mean(usd), "p50": np.percentile(wall, 50), "p95": np.percentile(wall, 95), "ttft50": np.percentile(ttft, 50)})
    return {k: round(float(np.mean([r[k] for r in res])), 5 if k == "usd" else 3) for k in res[0]}

sig = lambda r: json.dumps([r.get("answer"), r.get("cited_refs"), r.get("abstain"), r.get("retrieved_refs")], sort_keys=True, ensure_ascii=False)

def compare(s, gold, fb, fc, bname, cname):
    b, c = PR.config(gold, fb), PR.config(gold, fc); p = PR.paired(b, c)
    B, Cc = [PR.load(f) for f in fb], [PR.load(f) for f in fc]
    ids = list(b["mean_q"]); na = sum(b["mean_q"][i][0] == "a" for i in ids); nu = len(ids) - na
    d = lambda sel: round(sum((c["mean_q"][i][1] - b["mean_q"][i][1]) / (na if b["mean_q"][i][0] == "a" else nu) for i in sel), 3)
    p2 = {i for i in ids if any(P[i].get("pass2") for P in Cc)}
    changed = {i for i in ids if any(sig(B[n][i]) != sig(Cc[n][i]) for n in (0, 1))}
    hb, hc = constraints(fb, gold), constraints(fc, gold)
    ok = {"usd<=0.003": hc["usd"] <= 0.003, "p50<=5": hc["p50"] <= 5, "p95<=10": hc["p95"] <= 10, "ttft50<=base+0.10": hc["ttft50"] <= hb["ttft50"] + 0.10}
    return {"set": s, "base": bname, "cand": cname, "Perf_base": round(float(np.mean(b["perf_s"])), 3), "Perf_cand": round(float(np.mean(c["perf_s"])), 3),
            "dPerf": p["dPerf"], "se": p["se_Perf"], "verdict": p["verdict_Perf"], "dPerf_answerable": p["dPerf_answerable"], "dPerf_unanswerable": p["dPerf_unans"],
            "pass2_rate": round(float(np.mean([bool(r.get("pass2")) for P in Cc for r in P.values()])), 3),
            "dPerf_on_pass2_q": d(p2), "dPerf_on_other_q": d(set(ids) - p2), "n_changed": len(changed),
            "worse": sorted(i for i in changed if c["mean_q"][i][1] < b["mean_q"][i][1] - 1e-9),
            "dTotal": p["dTotal"], "se_Total": p["se_Total"], "hard_base": hb, "hard_cand": hc, "hard_ok": ok, "pass_all_hard": all(ok.values())}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("set"); ap.add_argument("base"); ap.add_argument("cands", nargs="+")
    ap.add_argument("--pool", default=""); ap.add_argument("--final", action="store_true"); a = ap.parse_args()
    if False:  # D6: holdout5 is seen (dev6)
        if not a.final: sys.exit("REFUSED: holdout5 needs --final")
        F.enable_blind()
    pool = a.pool.split(",") if a.pool else None
    if pool: H.SETS[a.set] = [f for sub in pool for f in H.SETS[sub]]
    gold = H.load_set(a.set); fb = judged(a.base, a.set, pool)
    rows = [compare(a.set, gold, fb, judged(cn, a.set, pool), a.base, cn) for cn in a.cands]
    out = os.path.join(RUNS, f"score_{a.set}_{a.base}_vs_{'_'.join(a.cands)}.json")
    json.dump(rows, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in rows: print(json.dumps(r, ensure_ascii=False))
