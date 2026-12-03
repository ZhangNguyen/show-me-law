"""0 LLM: policies base / P / P2 / R / R+P / R+P2 on dev4 (B's two base samples, replayed exactly) + holdout4 (shared samples), 2 samples,
refs=expand, J reused from each record's own judge file (no batch spill: an unchanged question keeps base J).
P2 = P but an `insufficient` answer is kept only with >= 2 verified claims. R+P = B's R; if R still abstains, fall back to P's kept answer."""
import os, sys, json, math
import numpy as np
import expand_refs as X  # sets up h_core with D5/C llm (no LLM call here)
sys.path.insert(0, r"C:\LegalRAG\scripts\eval"); import score as S, common
W = X.H.HWorld(); W.M = np.load(r"C:\LegalRAG\data\index\bge-m3\vectors.npy")
G = {x["id"]: x for x in common.load_set("dev5")}
L = lambda p: (common.load_run(p), json.load(open(p.replace(".jsonl", ".judge_sol.json"))))
BR = r"C:\LegalRAG\experiments\D5\B\runs"
src = {}
for n in (0, 1):
    Rr, Rj = L(rf"{BR}\R_s{n}_dev5.jsonl")
    for s, b, p in (("dev4", f"runs/Bbase_s{n}_dev4.jsonl", f"runs/PB_s{n}_dev4.jsonl"), ("holdout4", f"runs/base_s{n}_holdout4.jsonl", f"runs/P_s{n}_holdout4.jsonl")):
        (Br, Bj), (Pr, Pj) = L(b), L(p)
        for i in Br: src[(i, n)] = {"base": (Br[i], Bj), "P": (Pr[i], Pj), "R": (Rr[i], Rj)}
def pick(i, n, pol):
    s = src[(i, n)]; b, p, r = s["base"][0], s["P"][0], s["R"][0]
    kept = b["abstain"] and not p["abstain"]; ok2 = kept and (p.get("n_claims", 0) - p.get("bad_claims", 0)) >= 2
    if pol == "base": return s["base"]
    if pol == "P": return s["P"] if kept else s["base"]
    if pol == "P2": return s["P"] if ok2 else s["base"]
    if pol == "R": return s["R"] if r.get("pass2") else s["base"]
    if pol in ("R+P", "R+P2"):
        if r.get("pass2") and not r["abstain"]: return s["R"]
        return pick(i, n, pol[2:])
def perq(i, rec, J):
    g = G[i]
    if not g["expected_context_refs"]: return ("u", 10 * 0.15 * 0.5 * float(not rec.get("cited_refs")))
    sc = S.score_item(g["expected_context_refs"], rec.get("cited_refs", []), X.expand(W, g, rec.get("retrieved_refs", [])), (10,))
    return ("a", 10 * (0.25 * sc["cite_doc_art_cov"] + 0.15 * sc["cite_doc_art_cl_cov"] + 0.10 * sc["recall@10_doc_art"] + 0.35 * J.get(i, 0) / 2 + 0.075 * (1 - bool(rec.get("abstain")))))
ids = sorted({i for i, _ in src}); pols = ["base", "P", "P2", "R", "R+P", "R+P2"]
val = {p: {i: np.mean([perq(i, *pick(i, n, p))[1] for n in (0, 1)]) for i in ids} for p in pols}
kind = {i: "a" if G[i]["expected_context_refs"] else "u" for i in ids}
calls2 = {p: np.mean([pick(i, n, p) is src[(i, n)]["R"] for i in ids for n in (0, 1)]) for p in pols}
out = {}
for sub, f in (("dev4+holdout4", lambda i: True), ("dev4", lambda i: not i.startswith("h4_")), ("holdout4", lambda i: i.startswith("h4_"))):
    I = [i for i in ids if f(i)]
    for p in pols[1:]:
        r = {}
        for k in "au":
            d = np.array([val[p][i] - val["base"][i] for i in I if kind[i] == k])
            r[k] = (d.mean() if len(d) else 0, d.std(ddof=1) / math.sqrt(len(d)) if len(d) > 1 else 0, int((d != 0).sum()))
        dp = r["a"][0] + r["u"][0]; se = math.hypot(r["a"][1], r["u"][1])
        out[f"{sub}|{p}"] = {"dPerf": round(dp, 3), "se": round(se, 3), "d_ans": round(r["a"][0], 3), "d_unans": round(r["u"][0], 3), "changed_ans": r["a"][2], "changed_unans": r["u"][2], "pass2_rate": round(float(calls2[p]), 3)}
        print(f"{sub:14s} {p:5s} dPerf {dp:+.3f} ± {se:.3f}  ans {r['a'][0]:+.3f} unans {r['u'][0]:+.3f} (changed {r['a'][2]}/{r['u'][2]})  pass2 {calls2[p]:.1%}")
json.dump(out, open("runs/combo_dev4_h4.json", "w"), indent=1)
