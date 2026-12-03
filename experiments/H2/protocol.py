r"""H2 / debate 3: shared comparison protocol (B2). Paired, multi-sample, fixed judge (sol), load-robust timing.

  python protocol.py --ctx-base runs\ctx_A.json --ctx-cand runs\ctx_B.json      (debate 4: 0-LLM context sufficiency, see ctxsuff.py)
  python protocol.py --set dev --base runs\X_s0_M2_dev.jsonl,runs\X_s1_M2_dev.jsonl,... --cand runs\Y_s0...,...
Each run file needs its judge file next to it (<run>.judge_sol.json, from judge.py). Files may live in any experiments dir.
Samples = same config with NONCE 0,1,2 (prompt + "\n"*n => fresh luna sample). >=3 per config.

Perf is decomposed per question so that sum/mean over questions == rubric Perf (06 §2.1):
  answerable q : 10*(0.25*A + 0.15*B + 0.10*R + 0.35*J/2 + 0.15*0.5*(1-abstained))      averaged over answerable
  unanswerable : 10*0.15*0.5*(no cite)                                                     averaged over unanswerable
Per question, scores are averaged over samples first, then base/cand are paired => dPerf ± SE (Miller, arXiv 2411.00640).
Cost/Time = rubric 06 §2.2-2.3 [ƯT] per sample. t_det: with --cfg-base/--cfg-cand it is RE-TIMED in this process (single
thread, min of 3; recommended, H2 h_core only); otherwise MIN over the config's samples (the same code measured 36 vs 223 ms
p50 under CPU load). Verdict: |d| > 2 SE.
"""
import os, sys, json, math, argparse
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, r"C:\LegalRAG\scripts\eval"); sys.path.insert(0, HERE)
import score as S, h_core, rubric as RB

def load(p): return {r["id"]: r for r in (json.loads(l) for l in open(p, encoding="utf-8") if l.strip())}

def per_question(gold, pred, J):
    """-> {id: (kind, perf_contribution_before_averaging)}"""
    out = {}
    for g in gold:
        p = pred.get(g["id"], {"cited_refs": [], "retrieved_refs": [], "abstain": True})
        if not g["expected_context_refs"]:
            out[g["id"]] = ("u", 10 * 0.15 * 0.5 * float(not p.get("cited_refs"))); continue
        s = S.score_item(g["expected_context_refs"], p.get("cited_refs", []), p.get("retrieved_refs", []), (10,))
        j = J.get(g["id"], 0) / 2
        out[g["id"]] = ("a", 10 * (0.25 * s["cite_doc_art_cov"] + 0.15 * s["cite_doc_art_cl_cov"] + 0.10 * s["recall@10_doc_art"]
                                   + 0.35 * j + 0.15 * 0.5 * (1 - bool(p.get("abstain")))))
    return out

_W = {}
def retime(gold, cfg, method="M2", reps=3):
    """t_det re-measured in this process, single thread, min of `reps` (H2 h_core; cfg = the run's --cfg JSON).
    Run it when the machine is otherwise idle; both configs are timed back to back in the same process."""
    h_core.CFG.update(cfg); h_core.GP.P.update({"S1_HARD": h_core.CFG["S1_HARD"], "S1_LOW": h_core.CFG["S1_LOW"]})
    if h_core.CFG["EMB"] not in _W: _W[h_core.CFG["EMB"]] = h_core.HWorld()
    W = _W[h_core.CFG["EMB"]]; Q, _ = h_core.qembed([g["question"] for g in gold]); out = {}
    for g in gold:
        out[g["id"]] = min(h_core.contexts(W, method, g["question"], Q[g["question"]])["t_det"] for _ in range(reps)) * 1000
    return out

def cost_time(gold, preds, emb="06b", tdet=None):
    """per sample (Cost, Time, usd); t_det per question = `tdet` (retime) or min over samples."""
    G = {g["id"]: g for g in gold}; em = RB.EMB[emb]
    tmin = tdet or {i: min(p[i].get("t_det_ms", 0) for p in preds if i in p) for i in G}
    res = []
    for P in preds:
        costs, times = [], []
        for i, x in P.items():
            c = (em["usd"] if em["usd"] is not None else RB.PEMB * len(G[i]["question"]) / 3) + RB.PVEC
            t = tmin[i] / 1000 + RB.T_VEC
            for call in x.get("calls", []):
                a, o = call["in_chars"] / 3, call["out_chars"] / 3
                c += a * RB.PIN + o * RB.POUT; t += RB.wall(a, o)
            costs.append(c); times.append(t)
        cm = float(np.mean(costs)); p50 = np.percentile(times, 50) + em["t50"]; p90 = np.percentile(times, 90) + em["t90"]
        res.append((max(0.0, min(10.0, 10 - 2 * math.log2(cm / 0.001))), max(0.0, min(10.0, 12 - (0.5 * p50 + 0.5 * p90))), cm))
    return res

def config(gold, files, tdet=None):
    preds = [load(f) for f in files]; jf = [f.replace(".jsonl", ".judge_sol.json") for f in files]
    miss = [f for f in jf if not os.path.exists(f)]
    assert not miss, f"run judge.py first (judge = sol): {miss}"
    pq = [per_question(gold, P, json.load(open(j))) for P, j in zip(preds, jf)]
    ids = [g["id"] for g in gold]
    mean_q = {i: (pq[0][i][0], float(np.mean([s[i][1] for s in pq]))) for i in ids}
    ct = cost_time(gold, preds, tdet=tdet)
    perf_s = [np.mean([s[i][1] for i in ids if s[i][0] == "a"]) + np.mean([s[i][1] for i in ids if s[i][0] == "u"] or [0]) for s in pq]
    tot_s = [0.5 * pf + 0.25 * c + 0.25 * t for pf, (c, t, _) in zip(perf_s, ct)]
    return {"mean_q": mean_q, "perf_s": perf_s, "cost_s": [c for c, _, _ in ct], "time_s": [t for _, t, _ in ct], "usd_s": [u for _, _, u in ct], "total_s": tot_s}

def paired(base, cand):
    ids = list(base["mean_q"]); r = {}
    for kind in ("a", "u"):
        d = np.array([cand["mean_q"][i][1] - base["mean_q"][i][1] for i in ids if base["mean_q"][i][0] == kind])
        r[kind] = (float(d.mean()) if len(d) else 0.0, float(d.std(ddof=1) / math.sqrt(len(d))) if len(d) > 1 else 0.0, int((d != 0).sum()), len(d))
    dperf = r["a"][0] + r["u"][0]; se = math.sqrt(r["a"][1] ** 2 + r["u"][1] ** 2)
    dct = 0.25 * (np.mean(cand["cost_s"]) - np.mean(base["cost_s"])) + 0.25 * (np.mean(cand["time_s"]) - np.mean(base["time_s"]))
    # Cost/Time are [ƯT] and nearly deterministic given tokens; their SE comes from sample-to-sample spread
    v = lambda x: float(np.var(x, ddof=1)) / len(x) if len(x) > 1 else 0.0  # squared SE of a config's mean (0 with 1 sample)
    se_ct = 0.25 * math.sqrt(v(cand["cost_s"]) + v(base["cost_s"]) + v(cand["time_s"]) + v(base["time_s"]))
    dtot = 0.5 * dperf + dct; se_tot = math.sqrt((0.5 * se) ** 2 + se_ct ** 2)
    return {"dPerf": round(dperf, 3), "se_Perf": round(se, 3), "dPerf_answerable": round(r["a"][0], 3), "q_changed_ans": r["a"][2],
            "dPerf_unans": round(r["u"][0], 3), "q_changed_unans": r["u"][2], "dCostTime_in_Total": round(float(dct), 3),
            "dTotal": round(float(dtot), 3), "se_Total": round(se_tot, 3),
            "verdict_Perf": "better" if dperf > 2 * se and se > 0 else "worse" if dperf < -2 * se and se > 0 else "tie (|d|<=2SE)",
            "verdict_Total": "better" if dtot > 2 * se_tot and se_tot > 0 else "worse" if dtot < -2 * se_tot and se_tot > 0 else "tie (|d|<=2SE)"}

def summary(name, c):
    f = lambda v: f"{np.mean(v):.2f}±{np.std(v, ddof=1) if len(v) > 1 else 0:.2f}"
    return f"{name}: n_samples={len(c['perf_s'])} Perf {f(c['perf_s'])} Cost {f(c['cost_s'])} Time {f(c['time_s'])} Total {f(c['total_s'])}"

def ctx_compare(fb, fc):
    """debate 4, 0-LLM mode: paired context sufficiency (answerable questions with excerpts) + prompt tokens, overall and per
    category, from two ctxsuff.py outputs of the same set. SE = paired SD/sqrt(n) of the per-question 0/1 difference."""
    B, C = json.load(open(fb, encoding="utf-8")), json.load(open(fc, encoding="utf-8"))
    rb, rc = {r["id"]: r for r in B["rows"]}, {r["id"]: r for r in C["rows"]}
    assert B["set"] == C["set"] and set(rb) == set(rc), "different sets"
    def block(ids, name):
        a = [i for i in ids if rb[i]["answerable"] and rb[i]["n_seg"]]
        d = np.array([rc[i]["suff"] - rb[i]["suff"] for i in a], dtype=float)
        pb = np.mean([rb[i]["n_hit"] / rb[i]["n_seg"] for i in a]) if a else 0; pc = np.mean([rc[i]["n_hit"] / rc[i]["n_seg"] for i in a]) if a else 0
        tb, tc = [rb[i]["in_tok"] for i in ids], [rc[i]["in_tok"] for i in ids]
        return {"group": name, "n": len(a), "suff_base": int(sum(rb[i]["suff"] for i in a)), "suff_cand": int(sum(rc[i]["suff"] for i in a)),
                "gained": [i for i in a if rc[i]["suff"] and not rb[i]["suff"]], "lost": [i for i in a if rb[i]["suff"] and not rc[i]["suff"]],
                "d_suff_rate": round(float(d.mean()), 3) if len(d) else 0, "se": round(float(d.std(ddof=1) / np.sqrt(len(d))), 3) if len(d) > 1 else 0,
                "seg_cov_base": round(float(pb), 3), "seg_cov_cand": round(float(pc), 3),
                "in_tok_mean": [int(np.mean(tb)), int(np.mean(tc))], "in_tok_p90": [int(np.percentile(tb, 90)), int(np.percentile(tc, 90))]}
    ids = list(rb); out = [block(ids, "ALL")]
    for cat in sorted({rb[i]["cat"] for i in ids}):
        out.append(block([i for i in ids if rb[i]["cat"] == cat], cat))
    return out

def main():
    if "--ctx-base" in sys.argv:
        ap = argparse.ArgumentParser(); ap.add_argument("--ctx-base", required=True); ap.add_argument("--ctx-cand", required=True)
        a = ap.parse_args()
        for r in ctx_compare(a.ctx_base, a.ctx_cand): print(json.dumps(r, ensure_ascii=False))
        return
    ap = argparse.ArgumentParser(); ap.add_argument("--set", required=True); ap.add_argument("--base", required=True); ap.add_argument("--cand", required=True)
    ap.add_argument("--cfg-base", default=None, help="run cfg JSON of base: re-time t_det here (recommended)")
    ap.add_argument("--cfg-cand", default=None); ap.add_argument("--method", default="M2")
    a = ap.parse_args(); gold = h_core.load_set(a.set)
    tb = retime(gold, json.loads(a.cfg_base), a.method) if a.cfg_base else None
    tc = retime(gold, json.loads(a.cfg_cand), a.method) if a.cfg_cand else None
    if tb: print("t_det re-timed (ms p50) base", round(float(np.median(list(tb.values()))), 1), "cand", round(float(np.median(list(tc.values()))), 1))
    b, c = config(gold, a.base.split(","), tb), config(gold, a.cand.split(","), tc)
    if min(len(a.base.split(",")), len(a.cand.split(","))) < 3: print("WARNING: <3 samples per config; SE understates sampling noise")
    print(summary("base", b)); print(summary("cand", c))
    print(json.dumps(paired(b, c), ensure_ascii=False))

if __name__ == "__main__":
    main()
