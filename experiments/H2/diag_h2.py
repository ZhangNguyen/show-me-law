r"""H2 round 3: per-question diagnosis of holdout2 (allowed after the round-3 freeze; holdout2 is spent). 0 LLM calls.
Base config (r3+v3) contexts rebuilt with H2 h_core; scores from bên A's frozen runs in experiments\H\runs (read-only).
Bucket per answerable question: DOC_MISS (a gold doc not selected), INDOC_MISS (docs selected, some gold excerpt not in
context), CTX_OK (all excerpts in context).
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, r"C:\LegalRAG\scripts\eval")
import h_core as H, score as S

R = r"C:\LegalRAG\experiments\H\runs"
CFG = {"EMB": "06b", "S1_HARD": 0.40, "S1_LOW": 0.57, "VERIFY": "v3", "PARSE": "v2", "QUOTE": "v2", "UNITS": "dense"}

def runs(tag):
    out = []
    for n in (0, 1):
        p = os.path.join(R, f"e06{tag}_s{n}_M2_holdout2.jsonl")
        out.append(({json.loads(l)["id"]: json.loads(l) for l in open(p, encoding="utf-8")}, json.load(open(p.replace(".jsonl", ".judge_sol.json")))))
    return out

def main():
    H.CFG.update(CFG); H.GP.P.update({"S1_HARD": 0.40, "S1_LOW": 0.57})
    qs = H.load_set("holdout2"); W = H.HWorld(); Q, _ = H.qembed([x["question"] for x in qs])
    RB, RF = runs("base"), runs("final"); rows = []
    for x in qs:
        g = x["expected_context_refs"]
        if not g: continue
        c = H.contexts(W, "M2", x["question"], Q[x["question"]]); ctx = H.T.flat("\n".join(t for _, t in c["blocks"]))
        segs = [H.T.flat(s) for s in (x.get("source_excerpt") or "").split(" | ") if s.strip()]
        gdocs = {S.norm_doc(r["doc_number"]) for r in g}; sel = {S.norm_doc(s) for s in [W.dk[k]["so_hieu"] for k in c["sel"]]}
        miss_seg = [s for s in segs if s not in ctx]
        b = "DOC_MISS" if gdocs - sel else "INDOC_MISS" if miss_seg else "CTX_OK"
        def sc(rs):
            A = sum(S.score_item(g, P[x["id"]]["cited_refs"], [], (10,))["cite_doc_art_cov"] for P, _ in rs) / 2
            J = sum(Jd.get(x["id"], 0) for _, Jd in rs) / 4; ab = sum(P[x["id"]]["abstain"] for P, _ in rs) / 2
            return round(A, 2), round(J, 2), ab
        rows.append({"id": x["id"], "cat": x["category"], "bucket": b, "s1": round(c["s1"], 3), "missing_docs": sorted(gdocs - sel),
                     "miss_seg": len(miss_seg), "n_seg": len(segs), "base": sc(RB), "final": sc(RF),
                     "reason": RB[0][0][x["id"]].get("abstain_reason", "")[:40]})
    for r in rows: print(json.dumps(r, ensure_ascii=False))
    for b in ("DOC_MISS", "INDOC_MISS", "CTX_OK"):
        rs = [r for r in rows if r["bucket"] == b]
        if rs: print(b, len(rs), "base A/J mean", round(sum(r["base"][0] for r in rs) / len(rs), 3), round(sum(r["base"][1] for r in rs) / len(rs), 3),
                     "lost(A<1 or J<1)", sum(r["base"][0] < 1 or r["base"][1] < 1 for r in rs))

if __name__ == "__main__":
    main()
