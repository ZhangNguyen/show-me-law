r"""Agent G round 2, exp G6 (0 LLM): validate pipeline_final.py on v2 + complex (ALL = dev per orchestrator).
(1) reproduces F's P5 when UNION_P0=False (sanity), (2) effect of the P0 union, (3) DELTA grid at 1024d,
(4) gate: s1 distribution at 1024d, abstain correct/false, (5) score.py retrieval recall of retrieved_refs, timings.
Run: set PYTHONDONTWRITEBYTECODE=1 & C:\AI\LegalRAG\experiments\C\.venv\Scripts\python.exe C:\AI\LegalRAG\experiments\G\g6_pipeline_check.py
"""
import os, sys, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
import pipeline_final as PF
sys.path.insert(0, r"C:\AI\LegalRAG\scripts\eval")
import score as S

def load(p): return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]

def suff(gold, res):
    G = {g["id"]: g for g in gold}; ok = n = 0; tok = []; fails = []
    for r in res:
        g = G[r["id"]]
        if not g["expected_context_refs"]: continue
        n += 1; fc = PF.T.flat(r["context"]); segs = [PF.T.flat(s) for s in g["source_excerpt"].split(" | ") if s.strip()]
        hit = all(s in fc for s in segs); ok += hit; tok.append(len(r["context"]) / 3)
        if not hit: fails.append(g["id"])
    return {"all_in": f"{ok}/{n}", "tok_mean": int(np.mean(tok)), "tok_p90": int(np.percentile(tok, 90)), "fails": fails}

def main():
    v2 = load(r"C:\AI\LegalRAG\data\eval\legal_benchmark_v2.jsonl"); cx = load(r"C:\AI\LegalRAG\data\eval\legal_benchmark_complex.jsonl")
    gold = cx + v2; qs = [{"id": g["id"], "question": g["question"]} for g in gold]
    out = {}; W = None
    BASE = {"UNION_P0": False, "DELTA": 0.04, "TOP1": 5}
    for name, upd in (("F_P5_repro(TOP1=3)", {"TOP1": 3}), ("P5+P0_union_xref", {"UNION_P0": "xref", "TOP1": 3}),
                      ("union_units_only", {"UNION_P0": "units", "TOP1": 3}), ("delta0.02", {"DELTA": 0.02}),
                      ("G_final(P5,TOP1=5)", {})):
        PF.P.update(BASE); PF.P.update(upd)
        res, W = PF.run(qs, W=W, qcache=os.path.join(HERE, "pipeline_qemb_cache.npz"))
        out[name] = {"cx": suff(cx, [r for r in res if r["id"].startswith("cx")]), "v2": suff(v2, [r for r in res if not r["id"].startswith("cx")])}
        if name.startswith("G_final"):
            final = res
    PF.P.update(BASE)
    un = [r for r in final if r["id"].startswith("cx_un")]; an = [r for r in final if not r["id"].startswith("cx_un")]
    out["gate"] = {"unanswerable_abstained": f'{sum(r["abstain"] for r in un)}/{len(un)}', "answerable_abstained": f'{sum(r["abstain"] for r in an)}/{len(an)}',
                   "reasons_unans": {r["id"]: r["abstain_reason"] for r in un},
                   "false_abstain": {r["id"]: r["abstain_reason"] for r in an if r["abstain"]},
                   "s1_answerable_min_p5_p50": [round(min(r["s1"] for r in an), 3)] + [round(float(np.percentile([r["s1"] for r in an], p)), 3) for p in (5, 50)],
                   "s1_unanswerable": [r["s1"] for r in un]}
    sc, _ = S.score(gold, final)
    out["score_py_context_only"] = {k: {m: round(v, 3) for m, v in r.items() if m in ("n", "recall@5_doc_art", "recall@10_doc_art", "recall@10_doc", "abstain_no_cite")} for k, r in sc.items()}
    out["ctx_ms_p50_p95"] = [float(np.percentile([r["timings_ms"]["context"] for r in final], p)) for p in (50, 95)]
    out["world_build_s"] = round(W.build_s, 2); out["embed_cost_usd"] = PF.H.COST["embed"]
    with open(os.path.join(HERE, "g6_pred_context_only.jsonl"), "w", encoding="utf-8") as f:
        for r in final: r = dict(r); r.pop("context"); f.write(json.dumps(r, ensure_ascii=False) + "\n")
    json.dump(out, open(os.path.join(HERE, "g6_pipeline_check.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
