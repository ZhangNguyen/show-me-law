"""0 LLM: on context-sufficient answerable questions, why does R@10 (retrieved_refs, doc+Điều) miss gold refs?
Classes: gold Điều present in retrieved_refs but beyond rank 10 / doc present only as a 'toàn văn' or header block (article '') / absent."""
import sys, json, collections
sys.path.insert(0, r"C:\LegalRAG\scripts\eval"); sys.path.insert(0, "."); import common, score as S
for s in sys.argv[1:]:
    g = {x["id"]: x for x in common.load_set(s)}; R = common.load_run(f"runs/base_s0_{s}.jsonl"); SU = json.load(open(f"runs/suff_{s}.json"))
    c = collections.Counter(); n = 0
    for i, ok in SU.items():
        if not ok: continue
        refs = R[i]["retrieved_refs"]; key = lambda r: (S.norm_doc(r["doc_number"]) if hasattr(S, "norm_doc") else r["doc_number"], r.get("article", ""))
        for gr in g[i]["expected_context_refs"]:
            n += 1
            pos = [j for j, r in enumerate(refs) if r["doc_number"] == gr["doc_number"] and r.get("article", "") == gr.get("article", "")]
            if pos and pos[0] < 10: c["hit@10"] += 1
            elif pos: c["present, rank>10"] += 1
            elif any(r["doc_number"] == gr["doc_number"] and r.get("path") in ("toàn văn",) for r in refs): c["only in 'toàn văn' block"] += 1
            elif any(r["doc_number"] == gr["doc_number"] for r in refs): c["doc present, Điều label absent (header/slice)"] += 1
            else: c["doc absent from refs"] += 1
    print(s, "gold refs on suff questions", n, dict(c))
