"""0-LLM read-out of an adaptive run: pass-2 rate, who triggers it, context sufficiency before/after, prompt tokens.
Usage: ctx_ad.py <run.jsonl> <diag.json of the same set>"""
import json, sys, re
import numpy as np
sys.path.insert(0, r"C:\LegalRAG\experiments\H\vendor"); sys.path.insert(0, r"C:\LegalRAG\experiments\H")
import h_core as H
H.SETS["holdout4"] = ["holdout4_blind.jsonl"]
run = {r["id"]: r for r in map(json.loads, open(sys.argv[1], encoding="utf-8"))}
diag = {r["id"]: r for r in json.load(open(sys.argv[2], encoding="utf-8"))}
setname = sys.argv[1].rsplit("_", 1)[-1].split(".")[0]
gold = {x["id"]: x for x in H.load_set(setname)}
def segs(x):
    out = []
    for part in str(x.get("source_excerpt") or "").split(" | "):
        out += [s.strip(" .;,") for s in re.split(r"\s*(?:\.\.\.|…)\s*", part)]
    return [H.T.flat(s) for s in out if len(s) >= 8]
A = [i for i in run if diag[i]["answerable"]]
base_bad = {i for i in A if not diag[i]["base"]["suff"]}
p2 = {i for i in run if run[i].get("pass2")}
after = {i for i in A if run[i].get("ctx_text") and all(s in run[i]["ctx_text"] for s in segs(gold[i]))}
# abstained-by-gate questions have no ctx_text: fall back to base sufficiency
after |= {i for i in A if not run[i].get("ctx_text") and diag[i]["base"]["suff"]}
tok = [sum(c["in_chars"] for c in run[i]["calls"]) / 3 for i in run if run[i]["calls"]]
cx = lambda i: diag[i]["cat"] in ("multi_hop", "multi_doc")
print(f"pass2 {len(p2)}/{len(run)} | on complex {len([i for i in p2 if cx(i)])}/{sum(cx(i) for i in run)} | on base-insufficient {len(p2 & base_bad)}/{len(base_bad)}"
      f" | on unanswerable {len([i for i in p2 if not diag[i]['answerable']])}/{sum(not diag[i]['answerable'] for i in run)}")
print(f"ctx sufficiency base {len(A) - len(base_bad)}/{len(A)} -> after pass2 {len(after)}/{len(A)}; gained {sorted(after & base_bad)} lost {sorted(set(A) - after - base_bad)}")
print(f"input tokens/question (all LLM calls) mean {np.mean(tok):.0f} p90 {np.percentile(tok, 90):.0f}; base mean {np.mean([diag[i]['base']['tok'] for i in run]):.0f}")
print("abstain", sum(r["abstain"] for r in run.values()), "errors", sum("error" in r for r in run.values()))
print("sample needs:", [(i, run[i]["need"]) for i in list(p2)[:6] if run[i].get("need")])
