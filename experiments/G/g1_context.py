r"""Agent G round 1, exp G1 (no LLM): context sufficiency of context-assembly policies + embedding-dim truncation.
Question: does the context handed to the (single) LLM call contain EVERY gold source_excerpt segment, and every gold
(doc, Điều) unit (so the LLM can cite it)?  At what token cost?
Policies:
  C_base     : converged debate-1 policy (top-5 Điều + ≤3 intra-doc xref + VBHN footnotes + header of ≤2 docs)
  G_docdiv   : doc-diversified: docs within `delta` of top doc score (≤3) each get header + top Điều + effect Điều,
               + xref, + 1-hop linked docs (số hiệu mentioned in/by included docs, in corpus), + in-doc lexical zoom
               (best BM25 line-windows inside each included doc: reaches tables/appendix/deep sections)
  whole_top1 : whole text of top-1 doc (D-style); whole_top2: top-2 docs
Dense scores use C's cached corpus embeddings (qwen3-embedding-8b, 4096d) truncated to d dims (MRL) to test Vectorize's
1536-dim cap.  Dev/holdout split of the complex set is fixed in common.split_complex; delta is chosen on dev only.
Run: set PYTHONDONTWRITEBYTECODE=1 & C:\AI\LegalRAG\experiments\C\.venv\Scripts\python.exe C:\AI\LegalRAG\experiments\G\g1_context.py
"""
import os, re, json, time
import numpy as np
import common as G

XREF = re.compile(r"\bĐiều\s+(\d+[a-zđ]?)\b(?!\s*(?:của\s+)?(?:Luật|Nghị định|Thông tư|Quyết định|Nghị quyết|Bộ luật))")
REFNUM = re.compile(r"\d+\s*/\s*(?:\d{4}\s*/\s*)?(?:[A-ZĐa-zđСТ]+(?:\s*-\s*[A-ZĐa-zđ0-9СТ]+)+)")
EFFECT_TITLE = re.compile(r"hiệu lực|thi hành", re.I)

class Lines:
    """line windows (4 lines, stride 2) of every doc for in-doc lexical zoom; label = last 'Điều N' seen."""
    def __init__(s, c):
        s.bm, s.meta = G.BM25(), []
        for d in c.docs:
            L = c.full[d["key"]].split("\n"); lab = []; cur = ""
            for l in L:
                m = G.DIEU_RE.match(l)
                if m: cur = f"Điều {m.group(1)}"
                lab.append(cur)
            for st in range(0, len(L), 2):
                w = "\n".join(L[st:st + 4])
                s.bm.add(w); s.meta.append((d["key"], st, lab[st], w))
        s.by_doc = {}
        for i, m in enumerate(s.meta): s.by_doc.setdefault(m[0], []).append(i)

def unit_rank(c, sc, allow=None):
    """chunk scores -> units ranked by max chunk score; also doc scores (max)."""
    order = np.argsort(-sc)
    units, cbu, dsc = [], {}, {}
    for i in order[:400]:
        m = c.meta[i]
        if allow and m["key"] not in allow: continue
        u = c.unit_of[i]
        if u not in cbu: units.append(u); cbu[u] = []
        cbu[u].append(int(i)); dsc.setdefault(m["key"], float(sc[i]))
    return units, cbu, dsc

def utext(c, ids, cap):
    out, n = [], 0
    for i in ids:
        b = c.body(i)
        if n + len(b) > cap and out: break
        out.append(b[:cap]); n += len(b)
    return "\n".join(out)

def header(c, k): return c.body(c.by_doc[k][0])[:1000]

def xrefs(c, k, units_in_doc):
    ex = []
    for u in units_in_doc:
        ex += [(k, f"Điều {n}") for n in XREF.findall(" ".join(c.texts[i] for i in c.by_unit[u]))]
    return [x for x in dict.fromkeys(ex) if x in c.by_unit]

def effect_units(c, k):
    return [u for u in dict.fromkeys(c.unit_of[i] for i in c.by_doc[k])
            if not u[1].startswith("#") and EFFECT_TITLE.search(c.texts[c.by_unit[u][0]].split("\n", 1)[0].split(" | ", 1)[-1])][:1]

_MENT = {}
def linked_docs(c, k):
    """1-hop: docs in corpus whose số hiệu is mentioned in k, and docs that mention k (= a D1 `links` table)."""
    if not _MENT:
        for k2, t in c.full.items(): _MENT[k2] = {G.S.norm_doc(r) for r in REFNUM.findall(t)}
    me = G.S.norm_doc(c.dk[k]["so_hieu"])
    out = [c.short[n] for n in _MENT[k] if n in c.short and c.short[n] != k]
    out += [k2 for k2 in c.full if k2 != k and me in _MENT[k2]]
    return list(dict.fromkeys(out))

def c_base(c, units, cbu):
    top = units[:5]
    blocks = [(u, utext(c, cbu[u] + [i for i in c.by_unit[u] if i not in cbu[u]], 6000)) for u in top]
    extra = xrefs(c, top[0][0], [u for u in top[:3] if u[0] == top[0][0]])
    for u in top[1:3]:
        if u[0] != top[0][0]: extra += xrefs(c, u[0], [u])
    if not top[0][1].startswith("#"):
        extra += [x for x in c.by_unit if x[0] == top[0][0] and re.search(rf"\b{top[0][1]}\b", " ".join(c.texts[i] for i in c.by_unit[x]))]
    extra = [x for x in dict.fromkeys(extra) if x in c.by_unit and x not in top][:3]
    blocks += [(x, utext(c, c.by_unit[x], 6000)) for x in extra]
    body = "\n".join(t for _, t in blocks)
    notes = [c.fn[top[0][0]][n] for n in sorted(set(re.findall(r"\[(\d+)\]", body))) if n in c.fn[top[0][0]]]
    hd = list(dict.fromkeys(u[0] for u in top))[:2]
    ctx = "\n".join(header(c, k) for k in hd) + "\n" + body + "\n" + "\n".join(notes)
    return ctx, set(u for u, _ in blocks)

def g_docdiv(c, L, q, units, cbu, dsc, delta, zoom=2, link=True, per_doc=(3, 2, 2), cap=4000):
    docs = sorted(dsc, key=lambda k: -dsc[k]); top = dsc[docs[0]]
    inc = [k for k in docs[:3] if dsc[k] >= top - delta]
    blocks, used, notes = [], set(), []
    lsc = L.bm.scores(q) if zoom else None
    def add_unit(u, ids):
        if u in used or u not in c.by_unit: return
        used.add(u); blocks.append(utext(c, ids, cap))
    linked = []
    for r, k in enumerate(inc):
        blocks.append(f"[{c.dk[k]['so_hieu']} | đầu văn bản]\n" + header(c, k))
        mine = [u for u in units if u[0] == k][:per_doc[min(r, 2)]]
        for u in mine: add_unit(u, cbu[u] + [i for i in c.by_unit[u] if i not in cbu[u]])
        for u in effect_units(c, k) + xrefs(c, k, mine[:2])[:3]: add_unit(u, c.by_unit[u])
        if zoom:
            w = sorted(L.by_doc[k], key=lambda i: -lsc[i])[:zoom]
            blocks += [f"[{c.dk[k]['so_hieu']} | đoạn khớp, {L.meta[i][2] or 'phần đầu'}]\n" + L.meta[i][3] for i in w]
        if link and r == 0: linked = [k2 for k2 in linked_docs(c, k) if k2 not in inc]
    for k2 in linked[:2]:  # pull 1-hop linked doc's best unit by the SAME retrieval scores (no extra call)
        bu = [u for u in units if u[0] == k2][:1]
        if not bu: continue
        blocks.append(f"[{c.dk[k2]['so_hieu']} | văn bản liên quan]\n" + header(c, k2)[:500])
        for u in bu + effect_units(c, k2): add_unit(u, c.by_unit[u])
    body = "\n".join(blocks)
    for k in inc:
        notes += [c.fn[k][n] for n in sorted(set(re.findall(r"\[(\d+)\]", body))) if n in c.fn[k]]
    return body + "\n" + "\n".join(dict.fromkeys(notes)), used

def gold_units(c, g):
    out = []
    for r in g["expected_context_refs"]:
        k = c.short.get(G.S.norm_doc(r["doc_number"]))
        if k and r["article"]: out.append((k, "Điều " + G.S.norm_part(r["article"])))
    return list(dict.fromkeys(out))

def evaluate(c, L, qs, Q, dims, policies, split=None):
    Md = c.M[:, :dims]; Md = Md / np.linalg.norm(Md, axis=1, keepdims=True)
    Qd = Q[:, :dims]; Qd = Qd / np.linalg.norm(Qd, axis=1, keepdims=True)
    rows = []
    for q, qv in zip(qs, Qd):
        if not q["expected_context_refs"]: continue
        allow = ({G.norm_num(m.group(0)) for m in G.NUM_RE.finditer(q["question"])} & c.keyset) or None
        sc = Md @ qv
        units, cbu, dsc = unit_rank(c, sc, allow)
        segs = [G.norm(s) for s in q["source_excerpt"].split(" | ") if s.strip()]
        gu = gold_units(c, q)
        r = {"id": q["id"], "cat": q["category"], "split": (split or {}).get(q["id"], "v2")}
        r["recall5_unit"] = sum(u in units[:5] for u in gu) / max(1, len(gu))
        for name, fn in policies.items():
            t0 = time.perf_counter(); ctx, used = fn(c, L, q["question"], units, cbu, dsc); dt = time.perf_counter() - t0
            n = G.norm(ctx)
            hit = [s in n for s in segs]
            r[name] = {"all": all(hit), "seg": sum(hit) / len(hit), "unit": (sum(u in used for u in gu) / len(gu)) if gu and used is not None else None,
                       "chars": len(ctx), "ms": dt * 1000}
        rows.append(r)
    return rows

def summarize(rows, names, filt=lambda r: True):
    R = [r for r in rows if filt(r)]
    if not R: return {}
    out = {"n": len(R), "recall5_unit": round(float(np.mean([r["recall5_unit"] for r in R])), 3)}
    for nm in names:
        us = [r[nm]["unit"] for r in R if r[nm]["unit"] is not None]
        out[nm] = {"all_segs": f'{sum(r[nm]["all"] for r in R)}/{len(R)}', "seg_cov": round(float(np.mean([r[nm]["seg"] for r in R])), 3),
                   "gold_unit_in_ctx": round(float(np.mean(us)), 3) if us else None,
                   "tok_p50_est": int(np.median([r[nm]["chars"] for r in R]) / 3), "tok_p90_est": int(np.percentile([r[nm]["chars"] for r in R], 90) / 3),
                   "assemble_ms_p50": round(float(np.median([r[nm]["ms"] for r in R])), 1)}
    return out

def main():
    t0 = time.perf_counter(); c = G.Corpus(); L = Lines(c); build_s = time.perf_counter() - t0
    v2, cx = G.load(G.V2), G.load(G.CX); split = G.split_complex(cx)
    Qv, Qc = G.qemb("v2", [q["question"] for q in v2]), G.qemb("cx", [q["question"] for q in cx])
    out = {"build_s(parse+bm25+windows, 108 docs)": round(build_s, 2), "n_windows": len(L.meta), "embed_cost_usd_this_run": G.COST["embed"]}
    # (1) choose delta on complex DEV only
    tune = {}
    for d in (0.0, 0.02, 0.04, 0.06, 0.08):
        pol = {"G": lambda c, L, q, u, cb, ds, d=d: g_docdiv(c, L, q, u, cb, ds, d)}
        rows = evaluate(c, L, cx, Qc, 4096, pol, split)
        tune[d] = summarize(rows, ["G"], lambda r: r["split"] == "dev")["G"]
    out["delta_tuning_on_dev"] = tune
    best = max(tune, key=lambda d: (tune[d]["seg_cov"], -tune[d]["tok_p50_est"]))
    out["delta_chosen"] = best
    pols = {"C_base": lambda c, L, q, u, cb, ds: c_base(c, u, cb),
            "G_docdiv": lambda c, L, q, u, cb, ds: g_docdiv(c, L, q, u, cb, ds, best),
            "G_nozoom": lambda c, L, q, u, cb, ds: g_docdiv(c, L, q, u, cb, ds, best, zoom=0),
            "G_nolink": lambda c, L, q, u, cb, ds: g_docdiv(c, L, q, u, cb, ds, best, link=False),
            "whole_top1": lambda c, L, q, u, cb, ds: (c.full[sorted(ds, key=lambda k: -ds[k])[0]], None),
            "whole_top2": lambda c, L, q, u, cb, ds: ("\n".join(c.full[k] for k in sorted(ds, key=lambda k: -ds[k])[:2]), None)}
    names = list(pols)
    res = {}
    for dims in (4096, 1536, 1024, 512):
        rc = evaluate(c, L, cx, Qc, dims, pols if dims == 4096 else {"C_base": pols["C_base"], "G_docdiv": pols["G_docdiv"]}, split)
        rv = evaluate(c, L, v2, Qv, dims, pols if dims == 4096 else {"C_base": pols["C_base"], "G_docdiv": pols["G_docdiv"]})
        nm = names if dims == 4096 else ["C_base", "G_docdiv"]
        res[dims] = {"complex_dev": summarize(rc, nm, lambda r: r["split"] == "dev"),
                     "complex_holdout": summarize(rc, nm, lambda r: r["split"] == "holdout"),
                     "v2": summarize(rv, nm)}
        if dims == 4096:
            res[dims]["complex_by_cat"] = {cat: summarize(rc, ["C_base", "G_docdiv", "whole_top1"], lambda r, cat=cat: r["cat"] == cat)
                                           for cat in sorted({r["cat"] for r in rc})}
            res[dims]["complex_fails"] = {nm2: [(r["id"], r["split"], round(r[nm2]["seg"], 2)) for r in rc if not r[nm2]["all"]] for nm2 in names}
            res[dims]["v2_fails"] = {nm2: [r["id"] for r in rv if not r[nm2]["all"]] for nm2 in names}
    out["results"] = res
    json.dump(out, open(os.path.join(G.HERE, "g1_context.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
