"""0-LLM context sufficiency on dev5 for B's pass-2 variants (embedding bge-m3, own cache).
Per question: base | base+expand(sub-questions or q) [R2D ctx] | base+expand(AD `need` queries recorded in H/runs/complex,
i.e. LLM-written queries, as a proxy for R2) | K20. Writes runs/ctx0_dev5.json"""
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, run as R
H = C.H
CX = r"C:\LegalRAG\experiments\H\runs\complex"
need = {}
for f in ("devAD_dev4.jsonl", "h4AD_s0_holdout4.jsonl"):
    for r in map(json.loads, open(os.path.join(CX, f), encoding="utf-8")):
        if r.get("need"): need[r["id"]] = r["need"]
W = C.world(); qs = H.load_set("dev5"); Q = C.qembed_bge([x["question"] for x in qs])
sub = {x["id"]: s for s in C.SUBSETS for x in H.load_set(s)}
rows = []
for x in qs:
    q = x["question"]; C.set_cfg(); c = H.contexts(W, "M2", q, Q[q]); b0 = list(c["blocks"])
    tok = lambda b: round(len(H.gen_prompt(q, b)) / 3)
    r = {"id": x["id"], "sub": sub[x["id"]], "cat": x.get("category", ""), "answerable": bool(x["expected_context_refs"]) and bool(C.segs(x)),
         "qlen": len(q.split()), "nsub": len(H.subquestions(q)), "gate": H.GP.gate(W, q, c["sel"], c["s1"]),
         "base": {"suff": C.suff(x, b0), "tok": tok(b0)}}
    b = list(b0); R.expand(W, q, list(c["sel"]), b, H.subquestions(q) or [q], 9000); r["D"] = {"suff": C.suff(x, b), "tok": tok(b)}
    if x["id"] in need:
        b = list(b0); R.expand(W, q, list(c["sel"]), b, need[x["id"]], 9000); r["N"] = {"suff": C.suff(x, b), "tok": tok(b), "q": need[x["id"]]}
    C.set_cfg({"TOP1": 20, "TOPN": 5}); c2 = H.contexts(W, "M2", q, Q[q]); r["K20"] = {"suff": C.suff(x, c2["blocks"]), "tok": tok(c2["blocks"])}
    rows.append(r)
json.dump(rows, open(os.path.join(C.RUNS, "ctx0_dev5.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
A = [r for r in rows if r["answerable"]]
for v in ("base", "D", "K20"):
    print(v, f"{sum(r[v]['suff'] for r in A)}/{len(A)} tok~{np.mean([r[v]['tok'] for r in A]):.0f}")
print("N (AD need, on", sum('N' in r for r in A), "q):", f"{sum(r['N']['suff'] for r in A if 'N' in r)} vs base {sum(r['base']['suff'] for r in A if 'N' in r)}")
