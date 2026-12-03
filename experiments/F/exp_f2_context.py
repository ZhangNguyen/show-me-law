r"""F-E2 (weakness 1 + 2): context sufficiency (0 LLM). Does the context handed to the generator contain every gold excerpt?
Policies (all on C's Điều-level dense index, qwen3-embedding-8b, cached; questions embedded once, see common.py):
  P0  C converged default (exp11): top-5 Điều + intra-doc xref (<=3) + VBHN footnotes + header of <=2 docs
  P1  doc-aware: pick docs whose best chunk sim >= s1 - DELTA (<=3 docs); per doc its top Điều (3 for doc1, 2 others)
      + that doc's header + its effect Điều ('hiệu lực/thi hành') + issuing Điều + xref + footnotes
  P2  P1 + relation pull: in-corpus docs that a selected doc cites / that cite it (by số hiệu) are added (top-2 Điều)
      when their best sim >= s1 - DELTA_REL
  P3  P2 + read whole text of any selected doc shorter than SHORT chars (instead of its Điều)
  W1  whole text of top-1 doc (D-style);  WK  whole text of every doc selected by P2
Params tuned on DEV only (common.split_of); HOLDOUT reported untouched. Run: python ...\exp_f2_context.py [--grid]
"""
import os, sys, json, re, glob
import numpy as np
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tree as T
from common import load, split_of, qemb, E, X
from exp9_context import XREF, ranked_text

EFFECT = re.compile(r"hiệu lực|thi hành", re.I)
ISSUE = re.compile(r"kèm theo|Phụ lục|Danh mục|ban hành|Công bố|phê duyệt", re.I)
AMENDING = re.compile(r"sửa đổi|bổ sung|bãi bỏ|thay thế", re.I)
OPS = re.compile(r"^(\d+\.\s*|[a-zđ]\)\s*)?(Sửa đổi|Bổ sung|Thay thế|Bãi bỏ|Thay cụm từ|Điều chỉnh)")

class World:
    def __init__(s):
        s.docs, s.idx, s.texts, s.M = X.build()
        s.dk = {d["key"]: d for d in s.docs}; s.allkeys = set(s.dk)
        s.trees = {d["key"]: T.parse(os.path.join(E.RAW, d["file"])) for d in s.docs}
        s.full = {k: "\n".join(n["text"] for n in t["nodes"] if n["kind"] != "subsec") for k, t in s.trees.items()}
        s.by_unit = defaultdict(list)
        for i, m in enumerate(s.idx.meta): s.by_unit[X.unit(m)].append(i)
        s.chunk_doc = np.array([m["key"] for m in s.idx.meta])
        s.refs = {}
        for k, t in s.full.items():
            s.refs[k] = ({E.norm_num(m.group(0)) for m in E.NUM_RE.finditer(t)} & s.allkeys) - {k}
        s.cited_by = defaultdict(set)
        for k, rs in s.refs.items():
            for r in rs: s.cited_by[r].add(k)
        s.nidx = E.BM25(); s.nref = []  # lexical index over tree nodes (sections/rows of attachments, Điều), for intra-doc pick
        for k, t in s.trees.items():
            for n in t["nodes"]:
                if n["kind"] in ("dieu", "section", "appendix", "prose", "footnote") and n["text"]:
                    s.nidx.add(n["text"][:8000], {"key": k}); s.nref.append(n)
        s.fn = {k: {m.group(1): l for l in t.split("\n") for m in [re.match(r"^\[(\d+)\]", l)] if m} for k, t in s.full.items()}

    def header(s, k, cap=1500):
        return s.trees[k]["nodes"][0]["text"][:cap]

    def special(s, k):
        """effect Điều + issuing Điều of the main body (tree nodes), short."""
        out = []
        main = [n for n in s.trees[k]["nodes"] if n["kind"] == "dieu" and n["sub"] is None]
        eff = next((n for n in reversed(main) if EFFECT.search(n["lines"][0])), None)
        iss = next((n for n in main if ISSUE.search(n["lines"][0])), None)
        for n in (iss, eff):
            if n is not None and n not in [o for o in out]: out.append(n)
        return [n["text"][:2500] for n in out]

def unit_text(W, u, cbu):
    return ranked_text(W.texts, cbu.get(u, []) + [i for i in W.by_unit[u] if i not in cbu.get(u, [])], 6000)

def xref_units(W, top):
    extra = []
    for u in top[:3]:
        extra += [(u[0], f"Điều {n}") for n in XREF.findall(" ".join(W.texts[i] for i in W.by_unit[u]))]
    if top and not top[0][1].startswith("#"):
        extra += [x for x in W.by_unit if x[0] == top[0][0] and re.search(rf"\b{top[0][1]}\b", " ".join(W.texts[i] for i in W.by_unit[x]))]
    return [x for x in dict.fromkeys(extra) if x in W.by_unit and x not in top][:3]

def footnotes(W, k, body):
    return [W.fn[k][n] for n in sorted(set(re.findall(r"\[(\d+)\]", body))) if n in W.fn[k]]

def contexts(W, q, qv, P, exclude=frozenset()):
    """exclude: doc keys removed from the corpus (leave-one-doc-out negatives for the abstention experiment)."""
    M = W.M
    if exclude:
        M = W.M.copy(); M[np.isin(W.chunk_doc, list(exclude))] = 0
    units, cbu = X.retrieve(q, qv, W.idx, M, "denseR", W.allkeys - set(exclude))
    units = [u for u in units if u[0] not in exclude]
    sims = M @ qv
    found = {E.norm_num(m.group(0)) for m in E.NUM_RE.finditer(q)} & (W.allkeys - set(exclude))
    docbest = {}
    for i in np.argsort(-sims)[:400]:
        k = W.chunk_doc[i]
        if (found and k not in found) or k in exclude: continue
        docbest.setdefault(k, float(sims[i]))
    ranked_docs = sorted(docbest, key=lambda k: -docbest[k])
    s1 = docbest[ranked_docs[0]]
    out = {}
    # P0: C default
    top = units[:5]; ex = xref_units(W, top)
    body = "\n".join(unit_text(W, u, cbu) for u in top + ex)
    hd = list(dict.fromkeys(u[0] for u in top))[:2]
    out["P0"] = "\n".join(W.header(k, 1000) for k in hd) + "\n" + body + "\n" + "\n".join(footnotes(W, top[0][0], body))
    # P1 / P2 / P3
    sel = [k for k in ranked_docs[:3] if docbest[k] >= s1 - P["DELTA"]] or ranked_docs[:1]
    sel2 = list(sel)
    for k in sel:
        for r in sorted(W.refs[k] | W.cited_by[k]):
            if r not in sel2 and r in docbest and docbest[r] >= s1 - P["DELTA_REL"]: sel2.append(r)
    sel2 = sel2[:P["MAXDOCS"]]
    def build(docs, whole_short):
        parts = []
        for j, k in enumerate(docs):
            if whole_short and len(W.full[k]) <= P["SHORT"]:
                parts.append(W.full[k]); continue
            du = [u for u in units if u[0] == k][: (3 if j == 0 else 2)]
            parts.append(W.header(k)); parts += W.special(k)
            b = "\n".join(unit_text(W, u, cbu) for u in du + xref_units(W, du))
            parts.append(b); parts += footnotes(W, k, b)
        return "\n".join(parts)
    out["P1"] = build(sel, False)
    out["P2"] = build(sel2, False)
    out["P3"] = build(sel2, True)
    # P4: P3 + amendment operations of amending docs ("Sửa đổi/Bổ sung/Thay thế/Bãi bỏ ... như sau / cụm từ"):
    # they share few words with the question, so dense misses them (cx_md_05, cx_vr_02 on DEV)
    ops = []
    for k in sel2:
        trich_yeu = " ".join(l for l in W.trees[k]["nodes"][0]["lines"][:15] if l.isupper() and len(l) > 8)
        if AMENDING.search(trich_yeu):
            ls = [l for n in W.trees[k]["nodes"] if n["kind"] == "dieu" and n["sub"] is None for l in n["lines"] if OPS.match(l)]
            ops.append("\n".join(ls)[:P["OPSCAP"]])
    out["P4"] = out["P3"] + "\n" + "\n".join(ops)
    # P5: P4 + intra-doc lexical pick: top-2 tree nodes (section of an attachment/appendix, Điều) per selected doc by BM25,
    # for answers buried deep inside a long Điều/appendix that the Điều-level dense ranking does not surface
    picks = []
    for k in sel2:
        if len(W.full[k]) <= P["SHORT"]: continue  # already read whole
        for i, _ in W.nidx.search(q, P["PICK"], {k}):
            picks.append(W.nref[i]["text"][:2500])
    out["P5"] = out["P4"] + "\n" + "\n".join(picks)
    out["W1"] = W.full[ranked_docs[0]]
    out["WK"] = "\n".join(W.full[k] for k in sel2)
    return out, {"sel": sel, "sel2": sel2, "s1": s1, "docbest": {k: round(docbest[k], 3) for k in ranked_docs[:6]}}

DEFAULT = {"DELTA": 0.04, "DELTA_REL": 0.12, "MAXDOCS": 4, "SHORT": 12000, "OPSCAP": 4000, "PICK": 2}

def evaluate(W, Q, qs, P, verbose=False):
    rows = []
    for q in qs:
        if not q["expected_context_refs"]: continue
        segs = [T.flat(s) for s in q["source_excerpt"].split(" | ") if s.strip()]
        ctx, info = contexts(W, q["question"], Q[q["id"]], P)
        r = {"id": q["id"], "cat": q["category"], "split": split_of(q)}
        for name, c in ctx.items():
            fc = T.flat(c); hit = [s in fc for s in segs]
            r[name] = (all(hit), sum(hit) / len(hit), len(c))
        r["info"] = info
        rows.append(r)
    return rows

def summary(rows, names=("P0", "P1", "P2", "P3", "P4", "P5", "W1", "WK")):
    out = {}
    for grp in ("dev", "holdout"):
        rr = [r for r in rows if r["split"] == grp]
        if not rr: continue
        out[grp] = {"n": len(rr)}
        for n in names:
            out[grp][n] = {"all_in": f"{sum(r[n][0] for r in rr)}/{len(rr)}", "seg_cov": round(np.mean([r[n][1] for r in rr]), 3),
                           "tok_mean": int(np.mean([r[n][2] for r in rr]) / 3), "tok_p90": int(np.percentile([r[n][2] for r in rr], 90) / 3)}
    return out

def main():
    W = World(); Q = qemb()
    cx, v2 = load("cx"), load("v2")
    if "--grid" in sys.argv:  # tune on DEV only (cx dev + v2 dev): maximise P2 all_in, tie-break tokens
        dev = [q for q in cx + v2 if split_of(q) == "dev"]; best = None
        for d in (0.02, 0.04, 0.06, 0.08):
            for dr in (0.06, 0.09, 0.12, 0.15):
                for md in (3, 4):
                    P = dict(DEFAULT, DELTA=d, DELTA_REL=dr, MAXDOCS=md)
                    rows = evaluate(W, Q, dev, P)
                    sc = (sum(r["P2"][0] for r in rows), -np.mean([r["P2"][2] for r in rows]))
                    print(d, dr, md, sc[0], int(-sc[1] / 3), flush=True)
                    if best is None or sc > best[0]: best = (sc, P)
        print("BEST(dev)", best); P = best[1]
    else:
        P = DEFAULT
    res = {"params": P}
    for name, qs in (("cx", cx), ("v2", v2)):
        rows = evaluate(W, Q, qs, P); res[name] = summary(rows)
        res[name + "_fails"] = {n: [r["id"] for r in rows if not r[n][0]] for n in ("P0", "P2", "P3", "P4", "P5", "W1", "WK")}
        res[name + "_percat_P0_P2_P3"] = {}
        for c in sorted({r["cat"] for r in rows}):
            rr = [r for r in rows if r["cat"] == c]
            res[name + "_percat_P0_P2_P3"][c] = [f"{sum(r[n][0] for r in rr)}/{len(rr)}" for n in ("P0", "P2", "P3", "P4", "P5")]
        res[name + "_info"] = {r["id"]: r["info"] for r in rows if not r["P2"][0] or not r["P0"][0]}
    json.dump(res, open(os.path.join(HERE, "f2_context.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in res.items() if not k.endswith("_info")}, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
