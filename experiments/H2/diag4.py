r"""Debate 4 / B round 1 (b): classify every missing gold excerpt segment of a ctxsuff measurement (0 LLM).
  python diag4.py runs\ctx_final.json            (contexts rebuilt with H2 h_core + the cfg stored in the json)
Causes: SAI_VB (segment's doc not selected) | THIEU_VB_LIEN_KET (not selected, but linked by số hiệu to a selected doc:
amending / amended / cited) | SAI_DIEU (doc selected, Điều not in context, not referenced) | THIEU_DIEU_DAN_CHIEU (doc selected,
Điều referenced from the context, incl. "Điều N <loại> này") | DIEU_BI_CAT (Điều block present but cut by a cap) |
DIEU_HIEU_LUC (effect/transition Điều not picked) | PHU_LUC_BI_CAT / PHU_LUC_KHONG_LAY (appendix/section/prose node partly / not in context) | CHU_THICH | KHONG_DINH_VI (not found).
"""
import os, sys, json, re
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h_core as H

REF_IN = re.compile(r"\bĐiều\s+(\d+[a-zđ]?)\b(?:\s+(?:của\s+)?(?:Luật|Nghị định|Thông tư|Quyết định|Nghị quyết|Bộ luật)\s+này)?", re.I)

def main(path):
    M = json.load(open(path, encoding="utf-8")); H.CFG.update(M["cfg"]); H.GP.P.update({"S1_HARD": H.CFG["S1_HARD"], "S1_LOW": H.CFG["S1_LOW"]})
    qs = {x["id"]: x for x in H.load_set(M["set"])}; W = H.HWorld(); Q, _ = H.qembed([x["question"] for x in qs.values()])
    nodes = [(k, n, H.T.flat(n["text"])) for k, t in W.trees.items() for n in t["nodes"] if n["text"]]
    out, cnt = [], Counter()
    for r in M["rows"]:
        if not r["answerable"] or r["suff"] or not r["n_seg"]: continue
        x = qs[r["id"]]; c = H.contexts(W, "M2", x["question"], Q[x["question"]]); sel = set(c["sel"])
        ctx = H.T.flat("\n".join(t for _, t in c["blocks"]))
        arts_in = {(H.E.norm_num(b["doc_number"]), b.get("article", "")) for b, _ in c["blocks"]}
        gold_docs = {H.E.norm_num(g["doc_number"]) for g in x["expected_context_refs"]}
        causes = []
        for s in r["missing"]:
            hits = [(k, n) for k, n, f in nodes if s in f]
            hits.sort(key=lambda h: (h[0] not in gold_docs, h[0] not in sel, h[1]["kind"] == "preamble"))
            if not hits: causes.append(("KHONG_DINH_VI", "", "")); continue
            k, n = hits[0]
            if k not in sel:
                linked = any(k in (W.refs[j] | W.cited_by[j]) for j in sel)
                causes.append(("THIEU_VB_LIEN_KET" if linked else "SAI_VB", W.dk[k]["so_hieu"], n.get("article") or n.get("path", "")))
                continue
            head = H.T.flat(n["text"])[:150]
            if n["kind"] == "footnote": cz = "CHU_THICH"
            elif n["kind"] in ("appendix", "section", "prose") or not n.get("article"): cz = "PHU_LUC_BI_CAT" if head in ctx else "PHU_LUC_KHONG_LAY"
            elif (k, n["article"]) in arts_in or head in ctx: cz = "DIEU_BI_CAT"
            elif H.GP.EFFECT.search(n["lines"][0]): cz = "DIEU_HIEU_LUC"  # effect/transition Điều missed by W.special
            else:
                num = n["article"].replace("Điều", "").strip()
                ctx_k = H.T.flat(" ".join(t for b, t in c["blocks"] if H.E.norm_num(b["doc_number"]) == k))  # same-doc refs only
                cz = "THIEU_DIEU_DAN_CHIEU" if num in REF_IN.findall(ctx_k) else "SAI_DIEU"
            causes.append((cz, W.dk[k]["so_hieu"], n.get("article") or n.get("path", "")))
        main_cause = causes[0][0]; cnt[main_cause] += 1
        out.append({"id": r["id"], "cat": r["cat"], "miss": f"{len(r['missing'])}/{r['n_seg']}", "causes": causes,
                    "sel": r["sel"], "gold_docs": sorted(W.dk[g]["so_hieu"] for g in gold_docs if g in W.dk), "gate": r["gate"][:40]})
    for o in out: print(json.dumps(o, ensure_ascii=False))
    print(json.dumps({"n_insufficient": len(out), "main_cause": dict(cnt)}, ensure_ascii=False))

if __name__ == "__main__":
    main(sys.argv[1])
