r"""F-E1 (weakness 3 + 2): is every gold excerpt inside a parsed node whose deterministic citation equals the gold ref?
Compares Agent F's tree (tree.py: sub-docs, appendix, table rows) vs C's chunker (exp1_bm25.parse_doc, Điều or None).
No API calls. Run: python C:\AI\LegalRAG\experiments\F\exp_f1_citability.py
"""
import os, sys, json, time, re
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tree as T
from common import load, split_of, E, norm
sys.path.insert(0, r"C:\AI\LegalRAG\scripts\eval")
import score as S

RAW = r"C:\AI\LegalRAG\data\raw"

def main():
    t0 = time.perf_counter()
    trees = {os.path.basename(f): T.parse(f) for f in __import__("glob").glob(RAW + r"\*.docx")}
    t_parse = time.perf_counter() - t0
    cch = {f: E.parse_doc(f, E.extract(os.path.join(RAW, f))) for f in trees}
    res = defaultdict(Counter); fails = defaultdict(list); rowcites = []
    for setname in ("v2", "cx"):
        for q in load(setname):
            if not q["expected_context_refs"]: continue
            sf = q["source_file"]; files = list(sf.values()) if isinstance(sf, dict) else [sf]
            gold = defaultdict(set)
            for r in q["expected_context_refs"]:
                gold[S.norm_doc(r["doc_number"])].add(S.norm_part(r.get("article", "")))
            for seg in [T.flat(s) for s in q["source_excerpt"].split(" | ") if s.strip()]:
                key = (setname, q["category"])
                res[key]["segs"] += 1
                f = next((f for f in files if any(seg in T.flat(n["text"]) for n in trees[f]["nodes"])), None)
                # F tree
                if f is None:
                    res[key]["F_not_in_single_node"] += 1; fails["F"].append((q["id"], seg[:60]))
                else:
                    tr = trees[f]; dk = S.norm_doc(tr["so_hieu"])
                    n = next(n for n in tr["nodes"] if seg in T.flat(n["text"]))
                    ok = dk in gold and (S.norm_part(n["article"]) in gold[dk] or "" in gold[dk])
                    res[key]["F_cite_ok"] += ok; res[key]["F_kind_" + n["kind"]] += 1
                    if not ok: fails["F"].append((q["id"], n["kind"], n["article"], n["path"][:40], sorted(gold.get(dk, []))))
                    row = next((r for r in n["rows"] if seg in T.flat(r["text"])), None)
                    if row: rowcites.append((q["id"], f"{tr['so_hieu']} › {n['path']}" + (f" › STT {row['stt']}" if row["stt"] else "") + (f" (mã {row['code']})" if row["code"] else "")))
                # C chunker
                fc = next((f for f in files if any(seg in T.flat(c["text"].split("\n", 1)[-1]) for c in cch[f]["chunks"])), None)
                if fc is None:
                    res[key]["C_not_in_single_chunk"] += 1
                else:
                    d = cch[fc]; dk = S.norm_doc(d["so_hieu"])
                    c = next(c for c in d["chunks"] if seg in T.flat(c["text"].split("\n", 1)[-1]))
                    ok = dk in gold and (S.norm_part(c["dieu"] or "") in gold[dk] or "" in gold[dk])
                    res[key]["C_cite_ok"] += ok
                    if not ok: fails["C"].append((q["id"], c["dieu"], sorted(gold.get(dk, []))))
    tot = Counter()
    for k, v in res.items():
        tot.update(v)
    kinds = Counter(n["kind"] for t in trees.values() for n in t["nodes"])
    nrows = sum(len(n["rows"]) for t in trees.values() for n in t["nodes"])
    out = {"parse_s_108": round(t_parse, 2), "node_kinds": kinds, "table_rows": nrows,
           "per_set_category": {f"{a}/{b}": dict(v) for (a, b), v in sorted(res.items())}, "total": dict(tot),
           "row_citations_examples": rowcites[:12], "fails_F": fails["F"][:40], "fails_C_sample": fails["C"][:30]}
    json.dump(out, open(os.path.join(HERE, "f1_citability.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: out[k] for k in ("parse_s_108", "node_kinds", "table_rows", "total")}, ensure_ascii=False, indent=1))
    for k, v in sorted(res.items()):
        print(k, f"segs={v['segs']} F_ok={v['F_cite_ok']} C_ok={v['C_cite_ok']} F_miss={v['F_not_in_single_node']} C_miss={v['C_not_in_single_chunk']}")

if __name__ == "__main__":
    main()
