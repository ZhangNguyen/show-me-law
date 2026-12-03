r"""C round 2 (0-LLM): where does K1 lose Perf on answerable questions whose pass-1 context is sufficient (B's suff1)?
(1) decompose the loss (max 9.25/question) into A, B, R, J, U; (2) does the gold block's position in the prompt predict J<2
(the premise of 'Jev reorders blocks')? -> runs/r2_diag.json"""
import os, sys, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); RUNS = os.path.join(HERE, "runs")
sys.path.insert(0, r"C:\LegalRAG\experiments\H\vendor"); sys.path.insert(0, r"C:\LegalRAG\scripts\eval")
import f_tree as T, score as S
from c_feat import auc
import c_labels as CL
DIAG = {r["id"]: r for r in json.load(open(r"C:\LegalRAG\experiments\D6\B\diag_dev6.json", encoding="utf-8"))}

def segs(g): return [T.flat(s) for s in (g.get("source_excerpt") or "").split(" | ") if s.strip()]

rows = []
for s in ("dev4", "holdout3", "holdout4", "holdout5"):
    G = {g["id"]: g for g in CL.gold(s)}; d = json.load(open(os.path.join(RUNS, f"dump_{s}.json"), encoding="utf-8"))
    for i, g in G.items():
        if not g["expected_context_refs"] or not DIAG[i]["suff1"]: continue
        comp = []
        for n in (0, 1):
            v = d["runs"][f"K1_s{n}"][i]; r = v["rec"]
            J = json.load(open(CL.files("K1", s)[n].replace(".jsonl", ".judge_sol.json"))).get(i, 0)
            sc = S.score_item(g["expected_context_refs"], r["cited_refs"], r["retrieved_refs"], (10,))
            comp.append({"A": 2.5 * (1 - sc["cite_doc_art_cov"]), "B": 1.5 * (1 - sc["cite_doc_art_cl_cov"]), "R": 1.0 * (1 - sc["recall@10_doc_art"]),
                         "J": 3.5 * (2 - J) / 2, "U": 0.75 * bool(r["abstain"]), "Jraw": J, "pass2": r["pass2"]})
        blocks = d["runs"]["K1_s0"][i]["gens"][0]["blocks"] if d["runs"]["K1_s0"][i]["gens"] else []
        fl = [T.flat(t) for _, t in blocks]; pos = []
        for sg in segs(g):
            hit = [k for k, t in enumerate(fl) if sg in t]; pos.append(hit[0] if hit else len(fl))
        chars = np.cumsum([len(t) for _, t in blocks]) if blocks else [0]
        rows.append({"set": s, "id": i, "cat": g.get("category", ""), "loss": {k: float(np.mean([c[k] for c in comp])) for k in ("A", "B", "R", "J", "U")},
                     "Jmean": float(np.mean([c["Jraw"] for c in comp])), "pass2_any": any(c["pass2"] for c in comp),
                     "nblocks": len(blocks), "pos_first": min(pos) if pos else 0, "pos_last": max(pos) if pos else 0,
                     "chars_before_gold": int(chars[max(pos) - 1]) if pos and max(pos) > 0 else 0, "ctx_chars": int(chars[-1]) if blocks else 0,
                     "nseg": len(pos), "qlen": len(g["question"])})

if __name__ == "__main__":
    na = {"dev6": 369, "h5": 92}; out = {"n_suff1": len(rows)}
    for name, sel, den in (("dev6", None, 369), ("holdout5", "holdout5", 92)):
        R = [r for r in rows if sel is None or r["set"] == sel]
        out[f"loss_per_answerable_{name}"] = {k: round(sum(r["loss"][k] for r in R) / den, 3) for k in ("A", "B", "R", "J", "U")}
        out[f"loss_total_{name}"] = round(sum(sum(r["loss"].values()) for r in R) / den, 3)
    weak = [r for r in rows if r["Jmean"] < 2]; out["n_weak(Jmean<2)"] = len(weak)
    out["weak_by_cat"] = {c: sum(r["cat"] == c for r in weak) for c in sorted({r["cat"] for r in rows})}
    out["all_by_cat"] = {c: sum(r["cat"] == c for r in rows) for c in sorted({r["cat"] for r in rows})}
    for name, sel in (("cal dev4+h3", ("dev4", "holdout3")), ("chk h4+h5", ("holdout4", "holdout5"))):
        R = [r for r in rows if r["set"] in sel]; y = [r["Jmean"] < 2 for r in R]
        out[f"AUC weak {name}"] = {"n": len(R), "pos": sum(y), **{f: round(auc(y, [r[f] for r in R]), 3) for f in ("pos_first", "pos_last", "chars_before_gold", "ctx_chars", "nblocks", "nseg", "qlen")}}
    out["gold_at_block0_share"] = {"weak": round(np.mean([r["pos_first"] == 0 for r in weak]), 3), "strong": round(np.mean([r["pos_first"] == 0 for r in rows if r["Jmean"] == 2]), 3)}
    out["pos_last_median"] = {"weak": float(np.median([r["pos_last"] for r in weak])), "strong": float(np.median([r["pos_last"] for r in rows if r["Jmean"] == 2]))}
    json.dump({"summary": out, "rows": rows}, open(os.path.join(RUNS, "r2_diag.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(json.dumps(out, ensure_ascii=False, indent=1))
