r"""E2 policy check (0 LLM, Jev answers from jev_e2.jsonl): for the 49 sampled questions,
 - is Jev's top-j Điều (prob >= tau) already in the pass-1 context? (no -> 'trigger')
 - sufficiency of pass-1 context + Jev top-2 Điều (each capped at UNIT_CAP), and of the K1 pass-2 context + Jev Điều.
  python e2_policy.py"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "k1"))
import final_core as F
from diag import suff, pass2_blocks
H, E, GP = F.H, F.E, F.GP

def jev_units(W, k, r, n=2):
    pr = r["answers"]["dieu"]["probabilities"]; order = sorted(pr, key=lambda x: -pr[x])[:n]
    out = []
    for key in order:
        node = next((m for m in W.dorder[k] if "A" + "".join(c for c in m["article"].replace("Điều", "").replace("đ", "d") if c.isascii() and c.isalnum()) == key), None)
        if node is not None: out.append((node["article"], pr[key]))
    return out

def has_full(blocks, k, a, t):
    return any(E.norm_num(r["doc_number"]) == k and r.get("article", "") == a and len(x) >= 0.9 * len(t) for r, x in blocks) or         any(E.norm_num(r["doc_number"]) == k and r.get("path") == "toàn văn" for r, _ in blocks)

def add_dieu(W, k, blocks, arts, cbu):
    b = list(blocks); added = 0
    for a, _ in arts:
        u = (k, a)
        if u not in W.by_unit: continue
        t = GP.ranked_text(W.texts, cbu.get(u, []) + [i for i in W.by_unit[u] if i not in cbu.get(u, [])], H.CFG["UNIT_CAP"])
        if has_full(b, k, a, t): continue  # a slice of the Điều (slice_pick) does not count as having it
        b.append((GP.unit_ref(W, u), t)); added += 1
    return b, added

def main():
    W = F.world(); R = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, "jev_e2.jsonl"), encoding="utf-8"))}
    gold = {x["id"]: x for s in ("dev4", "holdout3", "holdout4", "holdout5") for x in H.load_set(s) if x["id"] in R}
    Q = F.qembed_bge([x["question"] for x in gold.values()]); rows = []
    for i, r in R.items():
        x = gold[i]; q = x["question"]; F.set_cfg({}); c = F.ctx(W, q, Q[q]); k = r["doc"]
        arts = jev_units(W, k, r, 2)
        full = lambda a: (k, a) in W.by_unit and has_full(c["blocks"], k, a, GP.ranked_text(W.texts, c["cbu"].get((k, a), []) + [i for i in W.by_unit[(k, a)] if i not in c["cbu"].get((k, a), [])], H.CFG["UNIT_CAP"]))
        b1, n1 = add_dieu(W, k, c["blocks"], arts, c["cbu"])
        b1top, _ = add_dieu(W, k, c["blocks"], arts[:1], c["cbu"])
        p2 = pass2_blocks(W, q, Q[q]); b2, _ = add_dieu(W, k, p2, arts, c["cbu"])
        rows.append({"id": i, "suff1": suff(c["blocks"], x), "suff1_jev1": suff(b1top, x), "suff1_jev2": suff(b1, x), "suff2": suff(p2, x), "suff2_jev2": suff(b2, x),
                     "top": [(a, p, full(a)) for a, p in arts], "added_chars": sum(len(t) for _, t in b1[len(c["blocks"]):]),
                     "ctx_chars": sum(len(t) for _, t in c["blocks"])})
    json.dump(rows, open(os.path.join(HERE, "e2_policy.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    n = len(rows); s = lambda key, rs: sum(r[key] for r in rs)
    for name, rs in (("all", rows), ("pass1-insufficient", [r for r in rows if not r["suff1"]]), ("pass1-sufficient", [r for r in rows if r["suff1"]])):
        print(name, len(rs), {k: s(k, rs) for k in ("suff1", "suff1_jev1", "suff1_jev2", "suff2", "suff2_jev2")})
        for tau in (0.0, 0.3, 0.5, 0.7):
            trig = [r for r in rs if any(not inn and p >= tau for _, p, inn in r["top"][:1])]
            trig2 = [r for r in rs if any(not inn and p >= tau for _, p, inn in r["top"])]
            print(f"   tau {tau}: trigger top1-missing {len(trig)}, top2-missing {len(trig2)}")
    import numpy as np
    print("added chars (top2) mean/p90", int(np.mean([r["added_chars"] for r in rows])), int(np.percentile([r["added_chars"] for r in rows], 90)),
          "pass1 ctx chars mean", int(np.mean([r["ctx_chars"] for r in rows])))

if __name__ == "__main__":
    main()
