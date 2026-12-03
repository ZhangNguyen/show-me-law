"""Self-check for score.py: python test_score.py  (asserts; prints OK)."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
from score import score, norm_doc, norm_part, load
R = lambda d, a="", c="", p="": dict(doc_number=d, article=a, clause=c, point=p)
approx = lambda a, b: abs(a - b) < 1e-9

# normalisation
assert norm_doc("10/2026/NQ-CP") == norm_doc("10/NQ-CP") == "10/NQ-CP"
assert norm_doc("437/QĐ-TTg") == norm_doc("437/QD-TTG") == norm_doc(" 437 / qđ - ttg")
assert norm_doc("21/2026/TT-BTС") == norm_doc("21/2026/TT-BTC")  # Cyrillic С
assert norm_part("Điều 2a.") == "2a" and norm_part("Khoản 1") == "1" and norm_part("Điểm đ") == "d" and norm_part("") == ""

gold = [
 dict(id="a", category="x", expected_context_refs=[R("10/2026/NQ-CP", "Điều 1", "Khoản 1")]),
 dict(id="b", category="y", expected_context_refs=[R("5/QĐ-TTg", "Điều 2"), R("6/NĐ-CP", "Điều 3", "Khoản 2")]),
 dict(id="c", category="y", expected_context_refs=[R("7/TT-BTC")]),   # no prediction -> 0
]
pred = [
 dict(id="a", answer="", cited_refs=[R("10/2026/NQ-CP", "Điều 1", "Khoản 2")],
      retrieved_refs=[R("99/QĐ-TTg", "Điều 1"), R("10/NQ-CP", "Điều 9"), R("10/NQ-CP", "Điều 1")]),
 dict(id="b", answer="", cited_refs=[R("5/QĐ-TTg", "Điều 2")],
      retrieved_refs=[R("6/ND-CP", "Điều 3"), R("5/QD-TTG", "Điều 2")]),
]
res, missing = score(gold, pred, (1, 3))
assert missing == ["c"]
x, y, al = res["x"], res["y"], res["ALL"]
assert x["n"] == 1 and y["n"] == 2 and al["n"] == 3
# item a: doc ok, article ok, clause wrong
assert x["cite_doc_any"] == 1 and x["cite_doc_art_any"] == 1 and x["cite_doc_art_cl_any"] == 0
assert x["recall@1_doc"] == 0 and x["recall@3_doc"] == 1 and x["recall@1_doc_art"] == 0 and x["recall@3_doc_art"] == 1
# items b (half of gold cited; clause-less gold matched at clause level) and c (missing = 0)
assert approx(y["cite_doc_cov"], (0.5 + 0) / 2) and approx(y["cite_doc_art_cl_cov"], 0.25)
assert approx(y["recall@1_doc"], (0.5 + 0) / 2) and approx(y["recall@3_doc"], 0.5)
assert approx(al["cite_doc_cov"], (1 + 0.5 + 0) / 3) and approx(al["recall@3_doc_art"], (1 + 1 + 0) / 3)

# shipped sample output vs real gold
here = os.path.dirname(__file__); base = os.path.join(here, "..", "..", "data", "eval")
g = load(os.path.join(base, "legal_benchmark_v2.jsonl")); p = load(os.path.join(base, "sample_system_output_v2.jsonl"))
r2, miss = score(g, p)
assert len(miss) == len(g) - len(p)
sub = [x for x in g if x["id"] in {q["id"] for q in p}]
r3, _ = score(sub, p)
A = r3["ALL"]  # hand-computed: 4 sample items (perfect / right doc, 1 of 2 refs cited / all wrong, gold only at rank 4 / perfect)
assert A["n"] == 4 and A["cite_doc_any"] == 0.75 and A["cite_doc_art_any"] == 0.75
assert approx(A["cite_doc_art_cl_cov"], 0.625) and A["recall@1_doc"] == 0.5 and A["recall@3_doc"] == 0.75 and A["recall@5_doc"] == 1.0
# unanswerable (empty gold refs): abstention only, excluded from ALL; missing prediction = 0
gu = [dict(id="u1", category="unanswerable", expected_context_refs=[]), dict(id="u2", category="unanswerable", expected_context_refs=[]),
      dict(id="u3", category="unanswerable", expected_context_refs=[]), gold[0]]
ru, mu = score(gu, [dict(id="u1", cited_refs=[]), dict(id="u2", cited_refs=[R("1/QĐ-TTg")]), pred[0]])
assert mu == ["u3"] and approx(ru["unanswerable"]["abstain_no_cite"], 1 / 3) and ru["ALL"]["n"] == 1
assert norm_part("Khoản 1, Điểm b") == "1" and norm_part("Điểm đ") == "d"  # regression: first label, not last
print("OK: score.py self-check passed")
