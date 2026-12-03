r"""Zero-cost post-process of exp3_pred_denseR_llm.jsonl: when the LLM cites an Điều without Khoản,
fill the Khoản deterministically (best idf-overlap Khoản inside that Điều, same as exp3 extractive).
Run: C:\AI\LegalRAG\experiments\C\.venv\Scripts\python.exe C:\AI\LegalRAG\experiments\C\exp3b_clausefill.py
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exp1_bm25 as E, exp3_v2 as X
HERE = os.path.dirname(os.path.abspath(__file__))
docs, idx, texts, _ = X.build()
by = {}
for i, m in enumerate(idx.meta):
    if m["dieu"]: by.setdefault((m["key"], m["dieu"]), []).append(i)
qs = {json.loads(l)["id"]: json.loads(l)["question"] for l in open(X.V2, encoding="utf-8")}
n_fill = 0; out = []
for l in open(os.path.join(HERE, "exp3_pred_denseR_llm.jsonl"), encoding="utf-8"):
    p = json.loads(l)
    for c in p["cited_refs"]:
        k = (E.norm_num(c.get("doc_number", "")), (c.get("article") or "").strip().rstrip("."))
        if not c.get("clause") and k in by:
            c["clause"] = X.best_clause(qs[p["id"]], "\n".join(X.idx_text(texts, by[k], 20000)), idx); n_fill += 1
    out.append(p)
with open(os.path.join(HERE, "exp3_pred_denseR_llm_fill.jsonl"), "w", encoding="utf-8") as f:
    for p in out: f.write(json.dumps(p, ensure_ascii=False) + "\n")
print("filled", n_fill)
