"""Run the round-2 D pipeline (nav2.py) UNCHANGED on legal_benchmark_complex.jsonl.
Only reads the `question` field before scoring. Allowed change: answer prompt may return "Không có trong dữ liệu" + no citations.
Batching knob (not pipeline logic): pack budget raised so the 31 answers fit the remaining free quota.
Usage: python complex.py route | answer | pred
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nav, nav2

SRC = r"C:\AI\LegalRAG\data\eval\legal_benchmark_complex.jsonl"
nav2.QS = [{"id": json.loads(l)["id"], "question": json.loads(l)["question"]} for l in open(SRC, encoding="utf-8") if l.strip()]
nav2.TO_ROUTE = [q for q in nav2.QS if not nav2.regex_docs(q["question"])]
_P = nav2.P
nav2.P = lambda f: _P("complex_" + f)  # route_1x.json -> complex_route_1x.json, answers.json -> complex_answers.json
nav2.ANS_P = nav2.ANS_P.replace("Chỉ trả JSON:", 'Nếu các văn bản không có thông tin để trả lời, ghi answer "Không có trong dữ liệu" và citations rỗng []. Chỉ trả JSON:')
assert "Không có trong dữ liệu" in nav2.ANS_P

def pred():
    r1 = json.load(open(nav2.P("route_1x.json"), encoding="utf-8"))["routes"]
    A = json.load(open(nav2.P("answers.json"), encoding="utf-8"))
    ans = {i: a for p in A["packs"] for i, a in (p["answers"] or {}).items()}
    with open(_P("complex_pred_D.jsonl"), "w", encoding="utf-8") as f:
        for q in nav2.QS:
            a = ans.get(q["id"]) or {}
            cited = [{"doc_number": c.get("so_hieu", ""), "article": c.get("dieu") or "", "clause": c.get("khoan") or ""}
                     for c in (a.get("citations") or []) if c.get("so_hieu")]
            ds = nav2.routed(q, r1)
            f.write(json.dumps({"id": q["id"], "answer": a.get("answer", ""), "cited_refs": cited,
                                "retrieved_refs": cited + [{"doc_number": d, "article": "", "clause": ""} for d in ds],
                                "routed_docs": ds, "quote": a.get("quote", "")}, ensure_ascii=False) + "\n")
    print("answered", len(ans), "of", len(nav2.QS))

if __name__ == "__main__":
    {"route": lambda: nav2.route(1), "answer": lambda: nav2.answer(budget=int(sys.argv[2]) if len(sys.argv) > 2 else 170_000),
     "pred": pred}[sys.argv[1]]()
