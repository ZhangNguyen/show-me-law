r"""Round-3 (Agent C): ONE free LLM call (nemotron-3-ultra:free) re-answering the 4 questions whose context changed
under the top5+xref+footnote policy (nodoc_020, nodoc_031, valid_025, valid_026); scored with the fixed score.py.
Run: C:\AI\LegalRAG\experiments\C\.venv\Scripts\python.exe C:\AI\LegalRAG\experiments\C\exp10_fixcheck.py
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, r"C:\AI\LegalRAG\scripts\eval")
import exp3_v2 as X, score as S
HERE = os.path.dirname(os.path.abspath(__file__))
IDS = ["nodoc_020", "nodoc_031", "valid_025", "valid_026"]
C = json.load(open(os.path.join(HERE, "exp9_ctx_xref_fn.json"), encoding="utf-8"))
parts = [X.PROMPT] + [f"\n===== CÂU HỎI id={i}: {C[i]['question']}\n[Các Điều: {C[i]['units']}]\n{C[i]['ctx']}" for i in IDS]
txt, usage, sec = X.llm("\n".join(parts))
arr = json.loads(txt[txt.index("["): txt.rindex("]") + 1]); by = {a["id"]: a for a in arr}
gold = {g["id"]: g for g in (json.loads(l) for l in open(X.V2, encoding="utf-8"))}
res = {}
for i in IDS:
    s = S.score_item(gold[i]["expected_context_refs"], by.get(i, {}).get("citations", []), [], (1,))
    res[i] = {"cite_doc_art_any": s["cite_doc_art_any"], "cite_doc_art_cl_any": s["cite_doc_art_cl_any"], "cited": by.get(i, {}).get("citations")}
out = {"sec": round(sec, 1), "usage": {k: usage.get(k) for k in ("prompt_tokens", "completion_tokens")}, "res": res}
json.dump(out, open(os.path.join(HERE, "exp10_fixcheck.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
