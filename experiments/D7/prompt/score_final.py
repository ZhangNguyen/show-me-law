r"""Score final runs: judge gpt-6.1-sol (experiments/H2/judge.py, batches of 6, our cache, 3 threads) + rubric 06 Perf paired per
question (H2/protocol.py, 2 samples) + hard constraints [ƯT] (rubric 06 cost/latency model).
  python score_final.py <set> <base_cfg> <cand_cfg> [<cand_cfg> ...] [--pool dev4,holdout3,holdout4] [--final]
--pool: <set> is the concatenation of per-subset runs (each judged on its own, as in rounds 1-2). holdout6 needs --final.
Reports per candidate: dPerf ± SE + verdict (|d| > 2SE), answerable / unanswerable parts, questions with vs without a second
pass, changed / worse questions, dTotal, and constraints (D6 user update): USD <= 0.005 incl. Jev, wall p50 <= 5 s, p95 <= 10 s, first char p50 <= base + 0.10 s."""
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

PJEV = 0.042e-6  # USD / Jev input token (BRIEF)
def _gc(ic, oc): return ic / 3 * RB.PIN + oc / 3 * RB.POUT
def constraints(fs, gold, walls=False):
    """rubric-06 cost/latency [ƯT]. S-J60 records (jev_* fields) follow experiments/D6/A/a_model.simulate(mode='spec'):
    Jev billed for every question that reaches the LLM; a flagged question (spec) starts pass 2 at T0 + Jev latency;
    a flagged question without pass 2 pays a wasted pass 2 (spec_p2_in_chars, output = median gen2 out_chars of the file, else 250)."""
    G = {g["id"]: g for g in gold}; res = []; W = []
    for f in fs:
        X = list(map(json.loads, open(f, encoding="utf-8")))
        o2 = [c["out_chars"] for x in X for c in x.get("calls", []) if c["kind"] == "gen2"]; o2d = float(np.median(o2)) if o2 else 250.0
        usd, wall, ttft = [], [], []
        for x in X:
            c = RB.PEMB * len(G[x["id"]]["question"]) / 3 + RB.PVEC; T0 = RB.T_VEC + 0.15; t = T0; tf = t  # Vectorize 0.05 s + embed 0.15 s [ƯT]
            calls = x.get("calls", [])
            if calls and "jev_miss_en" in x: c += (x.get("jev_tok") or 0) * PJEV
            g1 = next((k for k in calls if k["kind"] == "gen"), None); g2 = next((k for k in calls if k["kind"] == "gen2"), None)
            if g1 is not None and x.get("spec"):
                tj = x.get("jev_lat_s") or 1.0
                w1 = RB.wall(g1["in_chars"] / 3, g1["out_chars"] / 3); c += _gc(g1["in_chars"], g1["out_chars"]); e1 = T0 + w1
                if g2 is not None:
                    w2 = RB.wall(g2["in_chars"] / 3, g2["out_chars"] / 3); c += _gc(g2["in_chars"], g2["out_chars"])
                    t = max(e1, T0 + tj + w2); tf = max(e1, T0 + tj + w2 - 5.59 * g2["out_chars"] / 3000)
                else:
                    c += _gc(x["spec_p2_in_chars"], o2d); t = e1; tf = e1 - 5.59 * g1["out_chars"] / 3000
            else:
                for call in calls:
                    a, o = call["in_chars"] / 3, call["out_chars"] / 3; c += a * RB.PIN + o * RB.POUT; w = RB.wall(a, o)
                    tf = t + w - 5.59 * o / 1000; t += w  # first visible char = first token of the LAST (shown) generation
            usd.append(c); wall.append(t); ttft.append(tf)
        res.append({"usd": np.mean(usd), "p50": np.percentile(wall, 50), "p95": np.percentile(wall, 95), "ttft50": np.percentile(ttft, 50)}); W.append(wall)
    out = {k: round(float(np.mean([r[k] for r in res])), 5 if k == "usd" else 3) for k in res[0]}
    return (out, W) if walls else out

def boot_dp95(wb, wc, B=2000, seed=0):
    """paired bootstrap over questions of mean-over-samples p95 (cand - base) -> (lo, hi) 95% CI [ƯT model]"""
    rng = np.random.default_rng(seed); n = len(wb[0]); d = []
    for _ in range(B):
        i = rng.integers(0, n, n)
        d.append(np.mean([np.percentile(np.array(c)[i], 95) for c in wc]) - np.mean([np.percentile(np.array(b)[i], 95) for b in wb]))
    return round(float(np.percentile(d, 2.5)), 3), round(float(np.percentile(d, 97.5)), 3)

sig = lambda r: json.dumps([r.get("answer"), r.get("cited_refs"), r.get("abstain"), r.get("retrieved_refs")], sort_keys=True, ensure_ascii=False)

def compare(s, gold, fb, fc, bname, cname):
    b, c = PR.config(gold, fb), PR.config(gold, fc); p = PR.paired(b, c)
    B, Cc = [PR.load(f) for f in fb], [PR.load(f) for f in fc]
    ids = list(b["mean_q"]); na = sum(b["mean_q"][i][0] == "a" for i in ids); nu = len(ids) - na
    d = lambda sel: round(sum((c["mean_q"][i][1] - b["mean_q"][i][1]) / (na if b["mean_q"][i][0] == "a" else nu) for i in sel), 3)
    p2 = {i for i in ids if any(P[i].get("pass2") for P in Cc)}
    changed = {i for i in ids if any(sig(B[n][i]) != sig(Cc[n][i]) for n in (0, 1))}
    (hb, wb), (hc, wc) = constraints(fb, gold, True), constraints(fc, gold, True)
    ci = boot_dp95(wb, wc)
    ok = {"usd<=0.005": hc["usd"] <= 0.005, "p50<=5": hc["p50"] <= 5, "p95<=10": hc["p95"] <= 10, "ttft50<=base+0.10": hc["ttft50"] <= hb["ttft50"] + 0.10}
    return {"set": s, "base": bname, "cand": cname, "Perf_base": round(float(np.mean(b["perf_s"])), 3), "Perf_cand": round(float(np.mean(c["perf_s"])), 3),
            "dPerf": p["dPerf"], "se": p["se_Perf"], "verdict": p["verdict_Perf"], "dPerf_answerable": p["dPerf_answerable"], "dPerf_unanswerable": p["dPerf_unans"],
            "pass2_rate": round(float(np.mean([bool(r.get("pass2")) for P in Cc for r in P.values()])), 3),
            "dPerf_on_pass2_q": d(p2), "dPerf_on_other_q": d(set(ids) - p2), "n_changed": len(changed),
            "worse": sorted(i for i in changed if c["mean_q"][i][1] < b["mean_q"][i][1] - 1e-9),
            "dTotal": p["dTotal"], "se_Total": p["se_Total"], "hard_base": hb, "hard_cand": hc, "hard_ok": ok, "pass_all_hard": all(ok.values()),
            "dp95": round(hc["p95"] - hb["p95"], 3), "dp95_ci95_boot": ci, "n_spec": sum(bool(r.get("spec")) for P in Cc for r in P.values()) / 2,
            "jev_errors": sum(bool(r.get("jev_error")) for P in Cc for r in P.values()) / 2}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("set"); ap.add_argument("base"); ap.add_argument("cands", nargs="+")
    ap.add_argument("--pool", default=""); ap.add_argument("--final", action="store_true"); a = ap.parse_args()
    if a.set in ("holdout6", "holdout7"):
        if not a.final: sys.exit("REFUSED: holdout6 needs --final")
        F.enable_blind()
    pool = a.pool.split(",") if a.pool else None
    if pool: H.SETS[a.set] = [f for sub in pool for f in H.SETS[sub]]
    gold = H.load_set(a.set); fb = judged(a.base, a.set, pool)
    rows = [compare(a.set, gold, fb, judged(cn, a.set, pool), a.base, cn) for cn in a.cands]
    out = os.path.join(RUNS, f"score_{a.set}_{a.base}_vs_{'_'.join(a.cands)}.json")
    json.dump(rows, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in rows: print(json.dumps(r, ensure_ascii=False))
