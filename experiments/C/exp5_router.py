r"""Round-2 experiment (Agent C): test D's catalog router on the 41 no_doc_number v2 questions.
(a) LLM router: D's exact catalog string (imported from experiments/D/nav.py, read-only) + all 41 questions in ONE call
    (batched to save shared free quota; D's design is 1 call/question), model nemotron-3-ultra:free.
(b) Lexical catalog router at scale (D's plan for >500 docs: FTS on catalog fields -> top-50): BM25 over catalog lines.
(c) Cost of D's "read whole document": gold-doc size distribution for v2.
Run: C:\AI\LegalRAG\experiments\C\.venv\Scripts\python.exe C:\AI\LegalRAG\experiments\C\exp5_router.py
"""
import os, sys, json, re, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exp1_bm25 as E
import exp3_v2 as X
sys.path.insert(0, r"C:\AI\LegalRAG\experiments\D")
import nav as D  # D's parser + catalog, unchanged

HERE = os.path.dirname(os.path.abspath(__file__))

def main():
    gold = [json.loads(l) for l in open(X.V2, encoding="utf-8")]
    nod = [g for g in gold if g["category"] == "no_doc_number"]
    cat = "\n".join(f'{d["key"]} | {d["title"][:200]}' for d in D.DOCS)
    gk = {g["id"]: {D.key(r["doc_number"]) for r in g["expected_context_refs"]} for g in nod}
    out = {"catalog_chars": len(cat)}
    # (b) lexical catalog router
    idx = E.BM25()
    for d in D.DOCS: idx.add(f'{d["so_hieu"]} {d["title"]}', {"key": d["key"]})
    rk = {1: 0, 5: 0, 50: 0}
    for g in nod:
        top = [idx.meta[i]["key"] for i, _ in idx.search(g["question"], 50)]
        for k in rk: rk[k] += bool(gk[g["id"]] & set(top[:k]))
    out["lexical_catalog_doc_hit@1/5/50"] = {k: f"{v}/{len(nod)}" for k, v in rk.items()}
    # (c) whole-document read cost on v2 gold docs
    sizes = [len(D.BYKEY[D.key(g["expected_context_refs"][0]["doc_number"])]["text"]) for g in gold]
    out["v2_gold_doc_chars_p50"] = sorted(sizes)[len(sizes) // 2]
    out["v2_questions_gold_doc_gt_40k"] = f"{sum(s > 40000 for s in sizes)}/{len(sizes)}"
    # (a) LLM router, one batched call
    qs = "\n".join(f'{g["id"]}: {g["question"]}' for g in nod)
    prompt = (f"Danh mục văn bản (số hiệu | tên):\n{cat}\n\nVới MỖI câu hỏi dưới đây, chọn tối đa 2 văn bản chứa câu trả lời "
              f"(văn bản đúng nhất đứng trước).\n{qs}\n\n"
              'Trả DUY NHẤT JSON {"<id>": ["<số hiệu>", ...], ...}.')
    txt, usage, sec = X.llm(prompt, 12000)
    m = re.search(r"\{.*\}", txt, re.S); js = json.loads(m.group(0)) if m else {}
    top1 = any2 = 0; miss = []
    for g in nod:
        picks = [D.key(x) for x in js.get(g["id"], [])]
        top1 += bool(picks[:1] and picks[0] in gk[g["id"]]); any2 += bool(gk[g["id"]] & set(picks[:2]))
        if not gk[g["id"]] & set(picks[:2]): miss.append((g["id"], picks[:2], sorted(gk[g["id"]])))
    out["llm_router"] = {"model": X.GEN_MODEL, "top1": f"{top1}/{len(nod)}", "any_of_2": f"{any2}/{len(nod)}", "misses": miss,
                         "sec_one_call": round(sec, 1), "usage": usage}
    json.dump(out, open(os.path.join(HERE, "exp5_results.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
