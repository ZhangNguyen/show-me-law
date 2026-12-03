r"""Diagnose questions whose context misses a gold segment (0 LLM). Usage: why.py <set> <measure.json> <variant> [--all]
Per missing segment: the doc that holds it, whether that doc was selected, its fused/dense/BM25 doc rank, the Điều holding
the segment, that Điều's rank among the doc's dense units, and whether it is the effect Điều / internally referenced."""
import sys, json, re
import a_core as A
H, E, T = A.H, A.E, A.T
setname, mp, var = sys.argv[1], sys.argv[2], sys.argv[3]
M = {r["id"]: r for r in json.load(open(mp, encoding="utf-8"))["rows"]}
W = A.world(); qs = H.load_set(setname); Q = A.qembed_bge([x["question"] for x in qs]); A.set_cfg(json.load(open(mp, encoding="utf-8"))["variants"][var])
out = []
for x in qs:
    r = M[x["id"]]
    if not r["answerable"] or not r["n_seg"] or r[var]["suff"]: continue
    q = x["question"]; c = A.contexts(W, q, Q[q]); ctx = T.flat("\n".join(t for _, t in c["blocks"]))
    units, cbu, docbest, docorder, bmr, s1 = H.rank(W, q, Q[q], True, H.found_docs(W, q) or None)
    dd = sorted(docbest, key=lambda k: -docbest[k])
    sel = c["sel"]; info = []
    for s in A.segments(x):
        if s in ctx: continue
        hold = [(k, n) for k, t in W.trees.items() for n in t["nodes"] if n["kind"] in H.KINDS and s in H.nflat(n)]
        if not hold: info.append({"seg": s[:60], "where": "NOT FOUND IN CORPUS"}); continue
        k, n = hold[0]
        du = [u for u in units if u[0] == k]
        art = n["article"]; urank = next((j + 1 for j, u in enumerate(du) if u[1] == art), None)
        refd = any(f"Điều {m}" == art for m in H.INT_REF.findall("\n".join(t for rr, t in c["blocks"] if E.norm_num(rr["doc_number"]) == k)))
        info.append({"seg": s[:50], "doc": W.dk[k]["so_hieu"], "sel": k in sel, "fused": docorder.index(k) + 1 if k in docorder else None,
                     "dense": dd.index(k) + 1 if k in dd else None, "bm25": bmr.get(k, 99) + 1, "ds": round(docbest.get(k, 0), 3),
                     "art": art, "kind": n["kind"], "title": n["lines"][0][:60], "urank": urank, "int_ref": refd,
                     "refs_from_sel": any(k in W.refs[j] or k in W.cited_by[j] for j in sel)})
    out.append({"id": x["id"], "cat": x["category"], "s1": round(s1, 3), "sel": [W.dk[k]["so_hieu"] for k in sel],
                "top5": [(W.dk[k]["so_hieu"], round(docbest[k], 3)) for k in docorder[:5]], "q": q[:160], "miss": info})
for o in out: print(json.dumps(o, ensure_ascii=False))
