r"""H: list DEV questions with citation/abstention errors for one run (never used on holdout runs)."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, r"C:\LegalRAG\scripts\eval")
import h_core, score as S

def main(path):
    assert "_dev" in path, "dev only: holdout errors are not inspected before the last round"
    G = {g["id"]: g for g in h_core.load_set("dev")}
    for p in (json.loads(l) for l in open(path, encoding="utf-8")):
        g = G[p["id"]]
        if not g["expected_context_refs"]:
            if not p["abstain"]: print("UNANS-ANSWERED", p["id"], p["cited_refs"][:2])
            continue
        s = S.score_item(g["expected_context_refs"], p["cited_refs"], p["retrieved_refs"], (10,))
        if s["cite_doc_art_cov"] < 1 or p["abstain"]:
            print(f"== {p['id']} {g['category']} A={s['cite_doc_art_cov']:.2f} B={s['cite_doc_art_cl_cov']:.2f} R={s['recall@10_doc_art']:.2f}",
                  "ABS:" + p.get("abstain_reason", "")[:60] if p["abstain"] else "", "s1", p.get("s1"))
            print("   gold:", [(r["doc_number"], r["article"], r["clause"]) for r in g["expected_context_refs"]])
            print("   cite:", [(r["doc_number"], r["article"], r["clause"]) for r in p["cited_refs"]], "sel", p.get("sel"))

if __name__ == "__main__":
    main(sys.argv[1])
