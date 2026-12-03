"""Write <new_tag>_<set>.jsonl = <src_tag> records with retrieved_refs taken from a --no-llm run (answers/cites/judge unchanged)."""
import sys, json, shutil
src, refs, new, s = sys.argv[1:5]
R = {json.loads(l)["id"]: json.loads(l) for l in open(f"runs/{refs}_{s}.jsonl", encoding="utf-8")}
with open(f"runs/{new}_{s}.jsonl", "w", encoding="utf-8") as f:
    for l in open(f"runs/{src}_{s}.jsonl", encoding="utf-8"):
        r = json.loads(l); r["retrieved_refs"] = R[r["id"]]["retrieved_refs"]; f.write(json.dumps(r, ensure_ascii=False) + "\n")
shutil.copy(f"runs/{src}_{s}.judge_sol.json", f"runs/{new}_{s}.judge_sol.json")
