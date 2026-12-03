r"""Debate 4 / A round 2: paired LLM comparison of the frozen configs (runs/FROZEN_d4.json) on the dev4 HARD subset, 1 sample,
generator gpt-6-luna, judge gpt-6.1-sol (judge.py). Subset rule (fixed before any LLM run, from the 0-LLM yardstick of
M2-A-final, runs/d4r2/ctx_final.json): answerable AND (category multi_hop/multi_doc OR context insufficient) + all 12
unanswerable (U check: longer context must not make the LLM answer them).
Run: python d4_paired.py [cfgname ...]   -> runs/d4r2/<cfg>_M2_dev4.jsonl (+ .judge_sol.json), runs/d4r2/d4_paired.json
Quota errors: failed questions are recorded with "error" (never cached by llm.py) and dropped from the pairing for ALL configs.
"""
import os, sys, json, copy
import numpy as np
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "vendor")); sys.path.insert(0, HERE); sys.path.insert(0, r"C:\LegalRAG\scripts\eval")
import h_core as H, judge, score as S

OUT = os.path.join(HERE, "runs", "d4r2"); BASE_CFG = copy.deepcopy(H.CFG)
FZ = json.load(open(os.path.join(HERE, "runs", "FROZEN_d4.json"), encoding="utf-8"))

def subset():
    rows = json.load(open(os.path.join(OUT, "ctx_final.json"), encoding="utf-8"))["rows"]
    return [r["id"] for r in rows if (r["answerable"] and (r["cat"] in ("multi_hop", "multi_doc") or not r["suff"])) or not r["answerable"]]

def run(name, ids):
    p = os.path.join(OUT, f"{name}_M2_dev4.jsonl")
    H.CFG.clear(); H.CFG.update(copy.deepcopy(BASE_CFG)); H.CFG.update(FZ["configs"][name]["cfg"])
    H.GP.P.update({"S1_HARD": H.CFG["S1_HARD"], "S1_LOW": H.CFG["S1_LOW"]})
    qs = [x for x in H.load_set("dev4") if x["id"] in ids]; W = run.W = getattr(run, "W", None) or H.HWorld()
    Q, _ = H.qembed([x["question"] for x in qs])
    def job(x):
        try: return H.run_one(W, "M2", x, Q[x["question"]])
        except Exception as e: return {"id": x["id"], "error": str(e)[:300], "cited_refs": [], "retrieved_refs": [], "abstain": True, "calls": []}
    with ThreadPoolExecutor(4) as ex: res = list(ex.map(job, qs))
    with open(p, "w", encoding="utf-8") as f:
        for r in res: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    err = [r["id"] for r in res if "error" in r]
    try: J, miss = judge.judge_file(p)
    except Exception as e: J, miss = None, f"judge failed: {str(e)[:200]}"
    return {r["id"]: r for r in res}, J, err, miss

def perq(G, P, J):
    out = {}
    for i, p in P.items():
        g = G[i]
        if not g["expected_context_refs"]: out[i] = {"unans_ok": float(not p.get("cited_refs"))}; continue
        s = S.score_item(g["expected_context_refs"], p.get("cited_refs", []), p.get("retrieved_refs", []), (10,))
        out[i] = {"A": s["cite_doc_art_cov"], "B": s["cite_doc_art_cl_cov"], "R": s["recall@10_doc_art"], "J": J.get(i, 0) / 2,
                  "noabs": float(not p.get("abstain")), "in_tok": sum(c["in_chars"] for c in p.get("calls", [])) / 3,
                  "out_tok": sum(c["out_chars"] for c in p.get("calls", [])) / 3}
    return out

def perf_i(s):  # rubric 06/07 Perf weights per answerable question; U's answerable half = 0.5 * (1 - false abstain)
    return 10 * (0.25 * s["A"] + 0.15 * s["B"] + 0.10 * s["R"] + 0.35 * s["J"] + 0.15 * 0.5 * s["noabs"])

def main():
    names = sys.argv[1:] or list(FZ["configs"]); ids = set(subset()); G = {g["id"]: g for g in H.load_set("dev4")}
    R, bad = {}, set()
    for n in names:
        P, J, err, miss = run(n, ids); bad |= set(err)
        R[n] = {"P": P, "J": J, "err": err, "judge_missing": miss}
        print(n, "errors", len(err), "judge", "FAILED" if J is None else f"ok missing={miss}", flush=True)
    ok = [n for n in names if R[n]["J"] is not None]; keep = sorted(ids - bad)
    rep = {"subset_n": len(ids), "kept_n": len(keep), "dropped_errors": sorted(bad), "per_config": {}, "paired": {}}
    Q = {n: perq(G, {i: R[n]["P"][i] for i in keep}, R[n]["J"]) for n in ok}
    ans = [i for i in keep if G[i]["expected_context_refs"]]; una = [i for i in keep if not G[i]["expected_context_refs"]]
    for n in ok:
        q = Q[n]; m = lambda k: float(np.mean([q[i][k] for i in ans]))
        tin = [q[i]["in_tok"] for i in ans if q[i]["in_tok"]]
        rep["per_config"][n] = {"Perf_sub": round(float(np.mean([perf_i(q[i]) for i in ans])) + 10 * 0.15 * 0.5 * float(np.mean([q[i]["unans_ok"] for i in una])), 3),
                                **{k: round(m(k), 3) for k in ("A", "B", "R", "J", "noabs")},
                                "unans_abstain": f"{int(sum(q[i]['unans_ok'] for i in una))}/{len(una)}",
                                "gen_in_tok_mean": round(float(np.mean(tin))), "gen_in_tok_p90": round(float(np.percentile(tin, 90))),
                                "gen_out_tok_mean": round(float(np.mean([q[i]["out_tok"] for i in ans if q[i]["out_tok"]])))}
    base = names[0]
    for n in ok[1:] if base in ok else []:
        d = np.array([perf_i(Q[n][i]) - perf_i(Q[base][i]) for i in ans])
        du = float(np.mean([Q[n][i]["unans_ok"] - Q[base][i]["unans_ok"] for i in una])) if una else 0.0
        rep["paired"][f"{n} - {base}"] = {"dPerf_sub": round(float(d.mean()) + 10 * 0.15 * 0.5 * du, 3), "se_answerable": round(float(d.std(ddof=1) / np.sqrt(len(d))), 3),
                                          "dJ": round(float(np.mean([Q[n][i]["J"] - Q[base][i]["J"] for i in ans])), 3),
                                          "dA": round(float(np.mean([Q[n][i]["A"] - Q[base][i]["A"] for i in ans])), 3),
                                          "d_unans_abstain": round(du, 3), "win/tie/loss": [int((d > 1e-9).sum()), int((abs(d) <= 1e-9).sum()), int((d < -1e-9).sum())]}
    rep["errors"] = {n: R[n]["err"] for n in names}; rep["judge_missing"] = {n: R[n]["judge_missing"] for n in names}
    json.dump(rep, open(os.path.join(OUT, "d4_paired.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(rep, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
