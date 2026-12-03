"""0 LLM: context sufficiency per answerable question from a run's ctx_text (same rule as H/runs/complex/ctx_ad.py: every
source_excerpt segment, split on ' | ' and '...', is a substring of the flattened context). Gate-abstained -> False.
Writes runs/suff_<set>.json {id: bool} from the given run."""
import os, sys, json, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, r"C:\LegalRAG\experiments\H\vendor")
import common
from g_pipeline import T  # flat() used by the pipeline
def segs(x):
    out = []
    for part in str(x.get("source_excerpt") or "").split(" | "):
        out += [s.strip(" .;,") for s in re.split(r"\s*(?:\.\.\.|…)\s*", part)]
    return [T.flat(s) for s in out if len(s) >= 8]
if __name__ == "__main__":
    run = common.load_run(sys.argv[1]); setname = os.path.basename(sys.argv[1]).rsplit("_", 1)[-1].split(".")[0]
    out = {}
    for g in common.load_set(setname):
        if not g["expected_context_refs"]: continue
        s = segs(g); c = run[g["id"]].get("ctx_text") or ""
        out[g["id"]] = bool(s) and bool(c) and all(x in c for x in s)
    json.dump(out, open(os.path.join(HERE, "runs", f"suff_{setname}.json"), "w"), indent=0)
    print(setname, f"{sum(out.values())}/{len(out)}")
