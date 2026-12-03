r"""Agent G round 3, exp G8 (0 LLM, DEV only = complex + v2): why does G's pipeline put only 1 doc in context on
multi-doc questions?  Per variant: distinct docs in context, gold-doc coverage (every gold doc has >=1 block),
context sufficiency (tree.flat), tokens.  Reference: F's own context-only output on complex (r2_pred_cx_contextonly.jsonl,
read-only).  No holdout file is read.
Run: set PYTHONDONTWRITEBYTECODE=1 & C:\AI\LegalRAG\experiments\C\.venv\Scripts\python.exe C:\AI\LegalRAG\experiments\G\g8_multidoc.py
"""
import os, sys, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
import pipeline_final as PF
sys.path.insert(0, r"C:\AI\LegalRAG\scripts\eval")
import score as S

def load(p): return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]

def metrics(gold, res, refs_key="context_blocks"):
    G = {g["id"]: g for g in gold}; rows = []
    for r in res:
        g = G[r["id"]]
        if not g["expected_context_refs"]: continue
        docs = {S.norm_doc(b["doc_number"]) for b in r[refs_key]}
        gd = {S.norm_doc(x["doc_number"]) for x in g["expected_context_refs"]}
        fc = PF.T.flat(r["context"]); segs = [PF.T.flat(s) for s in g["source_excerpt"].split(" | ") if s.strip()]
        rows.append({"id": g["id"], "multi": len(gd) > 1, "ndocs": len(docs), "gold_docs_in": gd <= docs,
                     "all_in": all(s in fc for s in segs), "tok": len(r["context"]) / 3})
    out = {}
    for nm, f in (("multi_gold_doc", lambda x: x["multi"]), ("single_gold_doc", lambda x: not x["multi"])):
        R = [x for x in rows if f(x)]
        out[nm] = {"n": len(R), "docs_in_ctx_mean": round(float(np.mean([x["ndocs"] for x in R])), 2),
                   "all_gold_docs_in_ctx": sum(x["gold_docs_in"] for x in R), "all_in": sum(x["all_in"] for x in R),
                   "tok_p50": int(np.median([x["tok"] for x in R])), "fails": [x["id"] for x in R if not x["all_in"]]}
    return out

def main():
    v2 = load(r"C:\AI\LegalRAG\data\eval\legal_benchmark_v2.jsonl"); cx = load(r"C:\AI\LegalRAG\data\eval\legal_benchmark_complex.jsonl")
    gold = cx + v2; qs = [{"id": g["id"], "question": g["question"]} for g in gold]
    out = {}; W = None
    variants = {"G_r2_final(TOP1=5,no global top5)": {"UNION_P0": False, "TOP1": 5},
                "+global top5 units": {"UNION_P0": "units", "TOP1": 5},
                "+global top5 units, DELTA=0.08": {"UNION_P0": "units", "TOP1": 5, "DELTA": 0.08},
                "+global top5 units, TOP1=3 (=F selection)": {"UNION_P0": "units", "TOP1": 3}}
    for nm, upd in variants.items():
        PF.P.update({"UNION_P0": False, "TOP1": 5, "DELTA": 0.04}); PF.P.update(upd)
        res, W = PF.run(qs, W=W, qcache=os.path.join(HERE, "pipeline_qemb_cache.npz"))
        out[nm] = metrics(gold, res)
    # selection diagnostics on the final variant: how many docs pass DELTA at 1024d?
    PF.P.update({"UNION_P0": False, "TOP1": 5, "DELTA": 0.04})
    Fr = load(r"C:\AI\LegalRAG\experiments\F\r2_pred_cx_contextonly.jsonl")
    for r in Fr: r["context_blocks"] = r["context_refs"]
    out["F_r2 (own output, complex only)"] = metrics(cx, Fr)
    json.dump(out, open(os.path.join(HERE, "g8_multidoc.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
