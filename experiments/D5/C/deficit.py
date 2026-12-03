"""0 LLM: where is Perf lost? Per answerable question, the rubric-06 deficit (10 - Perf_q) split into A/B/R/J/U parts, grouped by
context sufficiency (diag) and category.
Usage: deficit.py <set> <diag.json> <run1.jsonl,run2.jsonl> [judge suffix]"""
import os, sys, json, collections, math
import numpy as np
sys.path.insert(0, r"C:\LegalRAG\scripts\eval"); HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import score as S, common
SET, DIAG, files = sys.argv[1], sys.argv[2], sys.argv[3].split(","); suf = sys.argv[4] if len(sys.argv) > 4 else "judge_sol"
gold = common.load_set(SET); _d = json.load(open(DIAG, encoding="utf-8")) if DIAG != "-" else {}
diag = {i: {"base": {"suff": v}} for i, v in _d.items()} if isinstance(_d, dict) else {r["id"]: r for r in _d}  # suff.py output or diag.py output
runs = [common.load_run(f) for f in files]; Js = [json.load(open(f.replace(".jsonl", f".{suf}.json"))) for f in files]
W = {"A": 2.5, "B": 1.5, "R": 1.0, "J": 3.5, "U": 0.75}
rows = []
for g in gold:
    if not g["expected_context_refs"]: continue
    parts = collections.defaultdict(list)
    for P, J in zip(runs, Js):
        p = P[g["id"]]; s = S.score_item(g["expected_context_refs"], p.get("cited_refs", []), p.get("retrieved_refs", []), (10,))
        parts["A"].append(W["A"] * (1 - s["cite_doc_art_cov"])); parts["B"].append(W["B"] * (1 - s["cite_doc_art_cl_cov"]))
        parts["R"].append(W["R"] * (1 - s["recall@10_doc_art"])); parts["J"].append(W["J"] * (1 - J.get(g["id"], 0) / 2))
        parts["U"].append(W["U"] * bool(p.get("abstain")))
    suff = diag.get(g["id"], {}).get("base", {}).get("suff")
    rows.append({"id": g["id"], "cat": g.get("category", "?"), "suff": suff, **{k: float(np.mean(v)) for k, v in parts.items()}})
n = len(rows)
def show(name, rs):
    tot = {k: sum(r[k] for r in rs) / n for k in W}  # contribution to the set-level Perf deficit
    print(f"{name:28s} n={len(rs):3d}  deficit {sum(tot.values()):.2f} = " + " ".join(f"{k} {v:.2f}" for k, v in tot.items()))
show("ALL answerable", rows)
for sv in (True, False): show(f"context suff={sv}", [r for r in rows if r["suff"] is sv])
for c in sorted({r["cat"] for r in rows}): show(f"cat {c}", [r for r in rows if r["cat"] == c])
for c in sorted({r["cat"] for r in rows}): show(f"cat {c} & suff", [r for r in rows if r["cat"] == c and r["suff"]])
