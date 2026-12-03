"""0 LLM upper bound [ƯT]: Perf change if a 'toàn văn' block in retrieved_refs counted for every Điều of that document it contains
(oracle: gold Điều of that doc inserted at the block's rank). Only R (weight 0.10) changes."""
import sys, json
import numpy as np
sys.path.insert(0, r"C:\LegalRAG\scripts\eval"); sys.path.insert(0, "."); import common, score as S
for s in sys.argv[1:]:
    g = common.load_set(s); R = common.load_run(f"runs/base_s0_{s}.jsonl"); d = []
    for x in g:
        if not x["expected_context_refs"]: continue
        refs = R[x["id"]]["retrieved_refs"]; new = []
        for r in refs:
            new.append(r)
            if r.get("path") == "toàn văn":
                new += [dict(doc_number=gr["doc_number"], article=gr["article"], clause="", path="") for gr in x["expected_context_refs"] if gr["doc_number"] == r["doc_number"]]
        a = S.score_item(x["expected_context_refs"], [], refs, (10,))["recall@10_doc_art"]; b = S.score_item(x["expected_context_refs"], [], new, (10,))["recall@10_doc_art"]
        d.append(b - a)
    print(s, f"R@10 {np.mean(d):+.3f} -> Perf {10*0.10*np.mean(d):+.3f} (upper bound)")
