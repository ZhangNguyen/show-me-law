"""Round-3 (Agent D), no LLM: (1) apply C's citation-format normaliser to D preds for parity, (2) per-question D vs C
diff by question type, (3) latency model from round-1 paid single-question calls, (4) 2-stage router recall at real 1x.
Run: python r3_compare.py
"""
import sys, os, json, re, statistics
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, r"C:\AI\LegalRAG\scripts\eval")
import score as S, nav, nav2
V2 = r"C:\AI\LegalRAG\data\eval\legal_benchmark_v2.jsonl"
CDIR = r"C:\AI\LegalRAG\experiments\C"

def split_clause(s):  # copied verbatim from experiments/C/exp3c_citenorm.py (importing it would rewrite C's file)
    s = s or ""
    head = re.split(r"(?i)[,;]?\s*điểm\b", s)[0]
    pt = re.search(r"(?i)điểm\s+([a-zđ])", s)
    m = re.match(r"^(\d+)([a-zđ])$", s.strip())
    if m: return [("Khoản " + m.group(1), m.group(2))]
    nums = re.findall(r"\d+", head)
    if not nums: return [(s, "")]
    return [("Khoản " + n, pt.group(1) if pt else "") for n in nums]
assert split_clause("Khoản 1, Điểm b") == [("Khoản 1", "b")] and split_clause("Khoản 1, 2") == [("Khoản 1", ""), ("Khoản 2", "")]

def art_clean(a):  # D-specific format noise: "Điều 5 (theo Chú thích [6])" -> "Điều 5"
    return re.sub(r"\s*\(.*?\)", "", a or "").strip()
assert art_clean("Điều 5 (theo Chú thích [6])") == "Điều 5"

load = lambda p: {json.loads(l)["id"]: json.loads(l) for l in open(p, encoding="utf-8") if l.strip()}
G = load(V2)
D = load(os.path.join(HERE, "pred_D.jsonl"))
with open(os.path.join(HERE, "pred_D_norm.jsonl"), "w", encoding="utf-8") as f:
    for p in D.values():
        refs = [{**c, "article": art_clean(c["article"]), "clause": cl, "point": pt}
                for c in p["cited_refs"] for cl, pt in split_clause(art_clean(c.get("clause", "")))]
        f.write(json.dumps({**p, "cited_refs": refs}, ensure_ascii=False) + "\n")
DN = load(os.path.join(HERE, "pred_D_norm.jsonl"))
CN = load(os.path.join(CDIR, "exp3_pred_denseR_llm_norm.jsonl"))
CR = load(os.path.join(CDIR, "exp3_pred_denseR_llm.jsonl"))

def sc(P, i): return S.score_item(G[i]["expected_context_refs"], P[i]["cited_refs"], P[i].get("retrieved_refs", []), (5,))
def agg(P, ids, m): return round(sum(sc(P, i)[m] for i in ids) / len(ids), 3)

# question types (deterministic, from gold refs / doc size)
size = lambda i: max(len(nav.BYKEY[nav.key(r["doc_number"])]["text"]) for r in G[i]["expected_context_refs"])
narts = lambda i: len({(nav.key(r["doc_number"]), r["article"]) for r in G[i]["expected_context_refs"]})
types = {"ALL": list(G), "no_doc_number": [i for i in G if G[i]["category"] == "no_doc_number"],
         "validity": [i for i in G if G[i]["category"] == "validity"],
         "multi_Dieu_gold(>=2 Điều)": [i for i in G if narts(i) >= 2],
         "single_Dieu_gold": [i for i in G if narts(i) == 1],
         "gold_doc>40k": [i for i in G if size(i) > 40000], "gold_doc<=40k": [i for i in G if size(i) <= 40000],
         "VBHN_gold": [i for i in G if "VBHN" in G[i]["expected_context_refs"][0]["doc_number"]]}
M = ("cite_doc_art_any", "cite_doc_art_cov", "cite_doc_art_cl_any", "cite_doc_art_cl_cov")
rep = {"by_type": {t: {"n": len(ids), **{f"{s}:{m}": agg(P, ids, m) for s, P in (("D", D), ("D_norm", DN), ("C", CR), ("C_norm", CN)) for m in M}}
                   for t, ids in types.items()}}
diff = []
for i in G:
    d, c = sc(DN, i), sc(CN, i)
    for m in ("cite_doc_art_cov", "cite_doc_art_cl_cov"):
        if abs(d[m] - c[m]) > 1e-9:
            diff.append({"id": i, "metric": m, "D": round(d[m], 2), "C": round(c[m], 2), "n_gold_Dieu": narts(i), "gold_kchars": size(i) // 1000,
                         "gold": [(r["doc_number"], r["article"], r["clause"]) for r in G[i]["expected_context_refs"]],
                         "D_cited": [(r["doc_number"], r["article"], r["clause"]) for r in DN[i]["cited_refs"]][:5],
                         "C_cited": [(r["doc_number"], r["article"], r["clause"]) for r in CN[i]["cited_refs"]][:5]})
rep["per_question_diffs"] = diff

# latency model from round-1 PAID single-question calls (gemini-3.1-flash-lite): s = a + b*in + c*out (least squares)
calls = [c for f in ("out_toc_google_gemini-3.1-flash-lite.jsonl", "out_tocl_google_gemini-3.1-flash-lite.jsonl", "out_full_google_gemini-3.1-flash-lite.jsonl")
         for r in map(json.loads, open(os.path.join(HERE, f), encoding="utf-8")) for _, c in r["calls"]]
X = [(1.0, c["in"] / 1000, c["out"] / 1000) for c in calls]; y = [c["s"] for c in calls]
def lstsq(X, y):  # 3x3 normal equations, stdlib only
    A = [[sum(x[i] * x[j] for x in X) for j in range(3)] for i in range(3)]; b = [sum(x[i] * t for x, t in zip(X, y)) for i in range(3)]
    for i in range(3):
        for k in range(i + 1, 3):
            f = A[k][i] / A[i][i]; A[k] = [a - f * c for a, c in zip(A[k], A[i])]; b[k] -= f * b[i]
    w = [0.0] * 3
    for i in (2, 1, 0): w[i] = (b[i] - sum(A[i][j] * w[j] for j in range(i + 1, 3))) / A[i][i]
    return w
a, bi, co = lstsq(X, y)
res = [t - (a + bi * x[1] + co * x[2]) for x, t in zip(X, y)]
rep["latency_model_gemini31fl"] = {"n_calls": len(calls), "in_tok_range": [min(c["in"] for c in calls), max(c["in"] for c in calls)],
                                   "s = a + b*in_k + c*out_k": [round(a, 3), round(bi, 4), round(co, 3)],
                                   "resid_sd_s": round(statistics.pstdev(res), 2)}
r1 = json.load(open(os.path.join(HERE, "route_1x.json"), encoding="utf-8"))["routes"]
A = json.load(open(os.path.join(HERE, "answers.json"), encoding="utf-8"))
cpt = sum(p["chars"] for p in A["packs"]) / sum(p["usage"]["in"] for p in A["packs"])  # nemotron chars/token on doc text
dtok = sorted(sum(len(nav.BYKEY[nav.key(d)]["text"]) for d in nav2.routed(q, r1)) / cpt for q in nav2.QS)
pred = lambda tin, tout=250: a + bi * tin / 1000 + co * tout / 1000
pct = lambda L, p: L[min(len(L) - 1, int(p * len(L)))]
rep["per_question_tokens_and_latency_est"] = {
    "D_full_doc_in_tok": {"p50": round(pct(dtok, .5)), "p90": round(pct(dtok, .9)), "max": round(dtok[-1]), "mean": round(sum(dtok) / len(dtok))},
    "C_top5_in_tok_mean": 2100,
    "est_wall_s_250_out_tok": {"C_2.1k": round(pred(2100), 2), "D_p50": round(pred(pct(dtok, .5)), 2), "D_p90": round(pred(pct(dtok, .9)), 2), "D_max": round(pred(dtok[-1]), 2)},
    "note": "extrapolation beyond 23k input tokens (max seen in round-1 paid calls) is an ESTIMATE"}

# 2-stage router at real 1x: BM25 (C's tokenizer) over D catalog lines -> recall@k on the 53 questions w/o in-corpus số hiệu
sys.path.insert(0, CDIR); import exp1_bm25 as CB
cat = nav2.catalog(1); idx = CB.BM25()
for e in cat: idx.add(nav2.line(e), e)
gold = lambda q: {nav.key(r["doc_number"]) for r in q["expected_context_refs"]}
rep["router_2stage_1x_bm25_catalog"] = {}
for sub, qs in (("all_53", nav2.TO_ROUTE), ("no_doc_41", [q for q in nav2.TO_ROUTE if q["category"] == "no_doc_number"])):
    rep["router_2stage_1x_bm25_catalog"][sub] = {f"recall@{k}": sum(bool(gold(q) & {nav.key(idx.meta[i]["key"]) for i, _ in idx.search(q["question"], k)}) for q in qs)
                                                 for k in (1, 3, 5, 10, 20, 30)} | {"n": len(qs)}
json.dump(rep, open(os.path.join(HERE, "r3_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in rep.items() if k != "per_question_diffs"}, ensure_ascii=False, indent=1))
for d in diff: print(d)
