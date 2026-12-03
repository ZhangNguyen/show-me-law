r"""Post-scoring error analysis for complex_pred_C.jsonl (gold read only AFTER scoring). No API calls.
Run: python C:\AI\LegalRAG\experiments\C\exp11b_analyze.py
"""
import json, sys
sys.path.insert(0, r"C:\AI\LegalRAG\scripts\eval"); import score as S
G = [json.loads(l) for l in open(r"C:\AI\LegalRAG\data\eval\legal_benchmark_complex.jsonl", encoding="utf-8")]
P = {json.loads(l)["id"]: json.loads(l) for l in open(r"C:\AI\LegalRAG\experiments\C\complex_pred_C.jsonl", encoding="utf-8")}
ans = [g for g in G if g["id"] in P and g["expected_context_refs"]]
agg = {}
for g in ans:
    s = S.score_item(g["expected_context_refs"], P[g["id"]]["cited_refs"], P[g["id"]]["retrieved_refs"], (5, 10))
    for m in ("cite_doc_art_any", "cite_doc_art_cov", "recall@10_doc_art"): agg[m] = agg.get(m, 0) + s[m]
    if s["cite_doc_art_cov"] < 1 or s["recall@10_doc_art"] < 1:
        print("==", g["id"], {k: round(v, 2) for k, v in s.items() if k in ("cite_doc_art_any", "cite_doc_art_cov", "recall@5_doc_art", "recall@10_doc_art")})
        print("  gold:", [(r["doc_number"], r["article"], r["clause"]) for r in g["expected_context_refs"]], "| note:", g.get("note", "")[:200])
        print("  cited:", [(c.get("doc_number"), c.get("article"), c.get("clause")) for c in P[g["id"]]["cited_refs"]])
        print("  retr:", [(r["doc_number"], r["article"]) for r in P[g["id"]]["retrieved_refs"]])
        print("  ans:", P[g["id"]]["answer"][:250]); print("  gt :", g["ground_truth"][:250])
print("answered-with-gold n=", len(ans), {k: round(v / len(ans), 3) for k, v in agg.items()})
