r"""Round-3 (Agent C): context sufficiency without LLM. For each v2 question, does the context handed to the LLM contain
EVERY gold source_excerpt segment (" | "-separated, verbatim from the docx)?  Compares context policies:
  top5_cap3000  : round-2 config (first chunks of each Điều up to 3000 chars)  -> what C actually ran
  top5_rank6000 : chunks of each Điều in retrieval-rank order, 6000-char cap
  top5_xref     : top5_rank6000 + intra-document cross-reference expansion (Điều cited by / citing the top-3 Điều), max +3
  wholedoc_top1 : whole text of the top-1 retrieved document (D-style reading)
Run: C:\AI\LegalRAG\experiments\C\.venv\Scripts\python.exe C:\AI\LegalRAG\experiments\C\exp9_context.py
"""
import os, sys, json, re, glob, unicodedata
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exp1_bm25 as E, exp2_hybrid as H, exp3_v2 as X

def norm(s): return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s.replace("\xa0", " "))).strip()
XREF = re.compile(r"\bĐiều\s+(\d+[a-zđ]?)\b(?!\s*(?:của\s+)?(?:Luật|Nghị định|Thông tư|Quyết định|Nghị quyết|Bộ luật))")

def ranked_text(texts, ids, cap):
    out, n = [], 0
    for i in ids:  # ids already in retrieval-rank order
        body = texts[i].split("\n", 1)[-1]
        if n + len(body) > cap and out: break
        out.append(body[:cap]); n += len(body)
    return "\n".join(out)

def main():
    docs, idx, texts, M = X.build(); dk = {d["key"]: d for d in docs}; allkeys = set(dk)
    full = {d["key"]: E.extract(os.path.join(E.RAW, d["file"])) for d in docs}
    by_unit = {}
    for i, m in enumerate(idx.meta): by_unit.setdefault(X.unit(m), []).append(i)
    qs = [json.loads(l) for l in open(X.V2, encoding="utf-8")]
    Q = np.vstack([H.embed([q["question"] for q in qs[i:i + 34]]) for i in range(0, len(qs), 34)])
    res = {k: {"ok": 0, "chars": []} for k in ("top5_cap3000", "top5_rank6000", "top5_xref", "top5_xref_fn", "wholedoc_top1")}
    # VBHN footnotes "[n] Điều này được bãi bỏ theo..." live at the end of the doc: index them per doc
    fn = {k: {m.group(1): l for l in t.split("\n") for m in [re.match(r"^\[(\d+)\]", l)] if m} for k, t in full.items()}
    fails = {k: [] for k in res}; dump = {}
    for q, qv in zip(qs, Q):
        units, cbu = X.retrieve(q["question"], qv, idx, M, "denseR", allkeys)
        segs = [norm(s) for s in q["source_excerpt"].split(" | ") if s.strip()]
        top = units[:5]
        ctx = {"top5_cap3000": "\n".join("\n".join(X.idx_text(texts, cbu[u], 3000)) for u in top),
               "top5_rank6000": "\n".join(ranked_text(texts, cbu[u] + [i for i in by_unit[u] if i not in cbu[u]], 6000) for u in top)}
        extra = []
        for u in top[:3]:
            body = " ".join(texts[i] for i in by_unit[u])
            extra += [(u[0], f"Điều {n}") for n in XREF.findall(body)]
        tgt = top[0][1]
        if not tgt.startswith("#"):
            extra += [x for x in by_unit if x[0] == top[0][0] and re.search(rf"\b{tgt}\b", " ".join(texts[i] for i in by_unit[x]))]
        extra = [x for x in dict.fromkeys(extra) if x in by_unit and x not in top][:3]
        ctx["top5_xref"] = ctx["top5_rank6000"] + "\n" + "\n".join(ranked_text(texts, by_unit[x], 6000) for x in extra)
        marks = set(re.findall(r"\[(\d+)\]", ctx["top5_xref"]))
        ctx["top5_xref_fn"] = ctx["top5_xref"] + "\n" + "\n".join(fn[top[0][0]][n] for n in sorted(marks) if n in fn[top[0][0]])
        ctx["wholedoc_top1"] = full[top[0][0]]
        dump[q["id"]] = {"question": q["question"], "units": [[dk[u[0]]["so_hieu"], u[1]] for u in top + extra], "ctx": ctx["top5_xref_fn"]}
        for k, c in ctx.items():
            c = norm(c); ok = all(s in c for s in segs)
            res[k]["ok"] += ok; res[k]["chars"].append(len(c))
            if not ok: fails[k].append(q["id"])
    out = {k: {"all_excerpts_in_context": f'{v["ok"]}/{len(qs)}', "ctx_chars_p50": int(np.median(v["chars"])),
               "ctx_chars_mean": int(np.mean(v["chars"])), "ctx_chars_p90": int(np.percentile(v["chars"], 90)),
               "ctx_tokens_mean_est": int(np.mean(v["chars"]) / 3.0), "fails": fails[k]} for k, v in res.items()}
    out["embed_cost_usd"] = H.COST["embed"]
    json.dump(dump, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "exp9_ctx_xref_fn.json"), "w", encoding="utf-8"), ensure_ascii=False)
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "exp9_context.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))

if __name__ == "__main__":
    main()
