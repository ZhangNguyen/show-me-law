r"""D6/B round 1, 0 LLM: where does K1 retrieval lose the gold context on dev6 (401 q)?
Per answerable question: gold docs / Điều, fused doc rank (docorder), selected (sel2), unit rank of each gold Điều inside its doc,
context sufficiency (all source_excerpt segments in flat context) for K1 pass 1 and for the pass-2 context (K20 + expand).
Writes diag_dev6.json (one row per question) and prints recall@k + sufficiency tables.  python diag.py"""
import os, sys, json
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "k1"))
import final_core as F
H, E, T, GP = F.H, F.E, F.T, F.GP
SUBS = {"dev4": "dev4", "holdout3": "holdout3", "holdout4": "holdout4", "holdout5": "holdout5"}

def segs(x): return [T.flat(s) for s in (x.get("source_excerpt") or "").split(" | ") if s.strip()]
def suff(blocks, x):
    c = T.flat("\n".join(t for _, t in blocks)); return all(s in c for s in segs(x))

def pass2_blocks(W, q, qv):
    F.set_cfg(dict(TOP1=20, TOPN=5)); c = F.ctx(W, q, qv); F.set_cfg({})
    b = list(c["blocks"]); F.expand(W, q, list(c["sel"]), b, H.subquestions(q) or [q]); return b

def main():
    W = F.world(); rows = []
    for sub in SUBS:
        qs = H.load_set(sub); Q = F.qembed_bge([x["question"] for x in qs])
        F.qembed_bge([s for x in qs for s in H.subquestions(x["question"])])  # one cache write per set
        for x in qs:
            q = x["question"]; F.set_cfg({}); H._A_Q = q
            units, cbu, docbest, docorder, bmr, s1 = H.rank(W, q, Q[q], True, H.found_docs(W, q) or None)
            c = F.ctx(W, q, Q[q]); sel = list(c["sel"])
            gdocs = list(dict.fromkeys(E.norm_num(r["doc_number"]) for r in x["expected_context_refs"]))
            gart = list(dict.fromkeys((E.norm_num(r["doc_number"]), r.get("article", "")) for r in x["expected_context_refs"]))
            urank = {}
            for k, a in gart:
                du = [GP.unit_ref(W, u)["article"] for u in units if u[0] == k]
                urank[f"{k}|{a}"] = du.index(a) if a and a in du else (None if a else -1)
            row = {"id": x["id"], "sub": sub, "cat": x.get("category", ""), "q": q, "answerable": bool(x["expected_context_refs"]),
                   "nsub": len(H.subquestions(q)), "s1": round(s1, 4), "sel": sel, "docorder10": docorder[:10],
                   "gdocs": gdocs, "gdoc_rank": {k: (docorder.index(k) if k in docorder else None) for k in gdocs},
                   "gart_unitrank": urank, "ctx_chars": sum(len(t) for _, t in c["blocks"])}
            if row["answerable"]:
                row["suff1"] = suff(c["blocks"], x)
                b2 = pass2_blocks(W, q, Q[q]); row["suff2"] = suff(b2, x); row["ctx2_chars"] = sum(len(t) for _, t in b2)
                row["miss_doc"] = [k for k in gdocs if k not in sel]
            rows.append(row)
    json.dump(rows, open(os.path.join(HERE, "diag_dev6.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    report(rows)

def report(rows):
    A = [r for r in rows if r["answerable"]]
    print("answerable", len(A), "unanswerable", len(rows) - len(A))
    by = defaultdict(list)
    for r in A: by[r["cat"]].append(r); by["ALL"].append(r)
    print("cat | n | suff1 | suff2 | all gold docs in sel | gold docs in fused top-k (k=1,2,3,5,10)")
    for k, rs in sorted(by.items()):
        inall = sum(not r["miss_doc"] for r in rs)
        rk = [sum(all(v is not None and v < kk for v in r["gdoc_rank"].values()) for r in rs) for kk in (1, 2, 3, 5, 10)]
        print(f"{k} | {len(rs)} | {sum(r['suff1'] for r in rs)} | {sum(r['suff2'] for r in rs)} | {inall} | {rk}")

if __name__ == "__main__":
    if "--report" in sys.argv: report(json.load(open(os.path.join(HERE, "diag_dev6.json"), encoding="utf-8")))
    else: main()
