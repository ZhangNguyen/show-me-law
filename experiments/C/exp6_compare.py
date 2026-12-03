r"""Round-3 (Agent C): per-question C vs D with the fixed score.py; split by gold-doc size. No API calls.
Run: python C:\AI\LegalRAG\experiments\C\exp6_compare.py
"""
import json, sys, glob, os
sys.path.insert(0, r"C:\AI\LegalRAG\scripts\eval"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import score as S, exp1_bm25 as E
G = [json.loads(l) for l in open(r"C:\AI\LegalRAG\data\eval\legal_benchmark_v2.jsonl", encoding="utf-8")]
load = lambda p: {json.loads(l)["id"]: json.loads(l) for l in open(p, encoding="utf-8")}
C = load(r"C:\AI\LegalRAG\experiments\C\exp3_pred_denseR_llm_norm.jsonl")
Craw = load(r"C:\AI\LegalRAG\experiments\C\exp3_pred_denseR_llm.jsonl")
D = load(r"C:\AI\LegalRAG\experiments\D\pred_D.jsonl")
size = {}
for f in glob.glob(E.RAW + r"\*.docx"):
    t = E.extract(f); size[S.norm_doc(E.parse_doc(os.path.basename(f), t)["so_hieu"])] = len(t)
def sc(p, g): return S.score_item(g["expected_context_refs"], p["cited_refs"], p.get("retrieved_refs", []), (5, 10))
rows = []
for g in G:
    c, cr, d = sc(C[g["id"]], g), sc(Craw[g["id"]], g), sc(D[g["id"]], g)
    rows.append((g["id"], size[S.norm_doc(g["expected_context_refs"][0]["doc_number"])] > 40000, c, cr, d))
for name, sel in (("ALL", lambda r: True), ("gold<=40k", lambda r: not r[1]), ("gold>40k", lambda r: r[1])):
    R = [r for r in rows if sel(r)]; n = len(R)
    f = lambda i, m: round(sum(r[i][m] for r in R) / n, 3)
    print(f"{name} n={n}  C_norm art={f(2,'cite_doc_art_any')} cl={f(2,'cite_doc_art_cl_any')} | C_raw art={f(3,'cite_doc_art_any')} cl={f(3,'cite_doc_art_cl_any')} | D art={f(4,'cite_doc_art_any')} cl={f(4,'cite_doc_art_cl_any')} | C r@5art={f(2,'recall@5_doc_art')} r@10art={f(2,'recall@10_doc_art')}")
print("diff doc+Dieu (C_norm vs D):")
for i, big, c, cr, d in rows:
    for m in ("cite_doc_art_any", "cite_doc_art_cl_any"):
        if c[m] != d[m]: print(" ", i, m, "C" if c[m] > d[m] else "D", "wins", "| big" if big else "")
