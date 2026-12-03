r"""Round 2 (0 LLM): evaluate pipeline_final (context-only) on v2 + complex (all complex = DEV per orchestrator).
 (a) context sufficiency (every gold excerpt in the context), tokens, ms, gold-node-in-context; per-question for G's 3 cases
 (b) the same metrics for C_base-equivalent (top-5 nodes only) on the same code path
 (c) gate at 1024 dims: s1 distributions on positives / leave-gold-docs-out negatives / real unanswerable;
     my 3-zone gate + province check vs G's anchor gate (G2b v1 and v2 re-implemented from experiments/G/g2_postproc.py)
Run: python C:\AI\LegalRAG\experiments\F\exp_r2_eval.py
"""
import os, sys, json, re, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pipeline_final as P, tree as T
from common import load, qemb
sys.path.insert(0, r"C:\AI\LegalRAG\scripts\eval")
import score as S

# ---- G's anchor gate (copied from experiments/G/g2_postproc.py, G2b; used read-only for comparison) ----
ANCH = [re.compile(r"\b[A-ZĐ][\wÀ-ỹ]*(?:\s+[a-zà-ỹ]+)?\s+\d+\b"), re.compile(r"(?<![.?!]\s)(?<!^)\b(?:[A-ZĐ][a-zà-ỹđ]+\b[ ]?){2,}")]
STOP_CAP = {"Nhà", "Tôi", "Mình", "Ở", "Theo", "Trong", "Công", "Gia", "Chồng", "Doanh", "Ngân", "Quy", "Hộ", "Nếu", "Đến", "Bầu", "Trường", "Hiện", "Ngoài", "Làm", "Bộ"}
DOCWORD = re.compile(r"^(Thông tư|Nghị định|Quyết định|Nghị quyết|Luật|Bộ luật|QĐ|NĐ|TT|NQ|Mẫu|Điều|Khoản|Phụ lục|Chỉ thị|Công văn|Kế hoạch|TNDN|Đường bộ)(?=\s)")
GPROV = {"Hà Nội", "Hồ Chí Minh", "TP.HCM", "Hải Phòng", "Đà Nẵng", "Huế", "Cần Thơ", "Lai Châu", "Điện Biên", "Sơn La", "Lạng Sơn", "Quảng Ninh", "Thanh Hóa",
         "Nghệ An", "Hà Tĩnh", "Cao Bằng", "Tuyên Quang", "Lào Cai", "Thái Nguyên", "Phú Thọ", "Bắc Ninh", "Hưng Yên", "Ninh Bình", "Quảng Trị", "Quảng Ngãi",
         "Gia Lai", "Khánh Hòa", "Lâm Đồng", "Đắk Lắk", "Đồng Nai", "Tây Ninh", "Vĩnh Long", "Đồng Tháp", "Cà Mau", "An Giang", "Quảng Bình", "Ninh Thuận"}
def g_anchors(C, q):
    a = set()
    for rx in ANCH:
        for m in rx.finditer(q):
            s = m.group(0).strip()
            if s.split()[0] in STOP_CAP: s = " ".join(s.split()[1:])
            if len(s.split()) >= 2 and not DOCWORD.match(s) and not re.search(r"năm \d{4}$", s): a.add(s)
    if not hasattr(C, "_vocab"): C._vocab = {w for t in C.full.values() for w in re.findall(r"\w+", t.lower())}
    return a | {w for w in re.findall(r"\w+", q) if re.fullmatch(r"[a-z]{4,}", w) and w not in C._vocab}
def g_gate(C, q, docbest):
    docs = sorted(docbest, key=lambda k: -docbest[k])[:2]
    txt = T.norm(" ".join(C.full[k] for k in docs)).lower(); an = g_anchors(C, q)
    miss = [x for x in an if T.norm(x).lower() not in txt]
    local = [k for k in docs[:1] if re.search(r"UBND|SGDDT|SGDĐT", C.trees[k]["so_hieu"].replace("Đ", "D").upper())]
    head = T.norm(" ".join(C.full[k][:600] for k in local)).lower()
    jmiss = [x for x in an if local and x in GPROV and T.norm(x).lower() not in head]
    return bool(miss), bool(miss or jmiss)

def main():
    C = P.Corpus(); Q0 = qemb(); Q = {k: P.unitnorm(v[:P.DIMS]) for k, v in Q0.items()}
    rows = []
    for name in ("v2", "cx"):
        for g in load(name):
            q = {"id": g["id"], "question": g["question"]}
            o = P.run_one(C, q, Q[g["id"]])
            nodes, docbest, s1, _ = P.retrieve(C, g["question"], Q[g["id"]])
            ga1, ga2 = g_gate(C, g["question"], docbest)
            r = {"id": g["id"], "set": name, "cat": g["category"], "y": int(bool(g["expected_context_refs"])), "kind": "pos" if g["expected_context_refs"] else "real_unans",
                 "s1": o["s1"], "zone": o["zone"], "scope_ok": o["scope_ok"], "g_v1": ga1, "g_v2": ga2, "tok": o["tokens_est"], "ms": o["ms_retrieve_assemble"]}
            if g["expected_context_refs"]:
                segs = [T.flat(s) for s in g["source_excerpt"].split(" | ") if s.strip()]
                fc = T.flat(o["context"]); r["all_in"] = all(s in fc for s in segs); r["seg_cov"] = sum(s in fc for s in segs) / len(segs)
                base = "\n".join(C.nodes[n]["text"] for n in nodes[:5])  # C_base-like core on the same retrieval
                r["base_all_in"] = all(s in T.flat(base) for s in segs); r["base_tok"] = len(base) // 3
                gold = {(S.norm_doc(x["doc_number"]), S.norm_part(x.get("article", ""))) for x in g["expected_context_refs"]}
                have = {(S.norm_doc(x["doc_number"]), S.norm_part(x["article"])) for x in o["context_refs"]}
                r["gold_art_in_ctx"] = sum(1 for x in gold if x in have or (x[1] == "" and any(h[0] == x[0] for h in have))) / len(gold)
                r["recall5"] = S.score_item(g["expected_context_refs"], [], o["retrieved_refs"], (5,))["recall@5_doc_art"]
                # LODO negative
                gk = {k for k in C.allkeys if S.norm_doc(k) in {S.norm_doc(x["doc_number"]) for x in g["expected_context_refs"]}}
                if gk:
                    on = P.run_one(C, q, Q[g["id"]], exclude=frozenset(gk))
                    nb, db, _, _ = P.retrieve(C, g["question"], Q[g["id"]], frozenset(gk))
                    l1, l2 = g_gate(C, g["question"], db)
                    rows.append({"id": g["id"] + "#lodo", "set": name, "cat": "lodo", "y": 0, "kind": "lodo", "s1": on["s1"], "zone": on["zone"],
                                 "scope_ok": on["scope_ok"], "g_v1": l1, "g_v2": l2})
            rows.append(r)
    pos = [r for r in rows if r["kind"] == "pos"]
    def frac(rr, f): return f"{sum(1 for r in rr if f(r))}/{len(rr)}"
    out = {"context": {}}
    for nm, rr in (("v2", [r for r in pos if r["set"] == "v2"]), ("cx", [r for r in pos if r["set"] == "cx"])):
        out["context"][nm] = {"F_final_all_in": frac(rr, lambda r: r["all_in"]), "C_base_core_all_in": frac(rr, lambda r: r["base_all_in"]),
                              "seg_cov": round(np.mean([r["seg_cov"] for r in rr]), 3), "gold_art_in_ctx": round(np.mean([r["gold_art_in_ctx"] for r in rr]), 3),
                              "recall@5_doc_art": round(np.mean([r["recall5"] for r in rr]), 3),
                              "tok_p50": int(np.median([r["tok"] for r in rr])), "tok_p90": int(np.percentile([r["tok"] for r in rr], 90)),
                              "base_tok_p50": int(np.median([r["base_tok"] for r in rr])),
                              "ms_p50": float(np.median([r["ms"] for r in rr])), "ms_p95": round(float(np.percentile([r["ms"] for r in rr], 95)), 1),
                              "fails": [r["id"] for r in rr if not r["all_in"]], "base_fails": [r["id"] for r in rr if not r["base_all_in"]]}
    out["G_cases"] = {i: {k: r[k] for k in ("all_in", "seg_cov", "tok", "ms", "zone")} for r in pos for i in ("cx_md_04", "cx_md_06", "cx_vr_02") if r["id"] == i}
    neg = [r for r in rows if r["y"] == 0]; real = [r for r in rows if r["kind"] == "real_unans"]
    pct = lambda v: [round(float(np.percentile(v, p)), 3) for p in (5, 25, 50, 75, 95)]
    out["s1_dist_1024"] = {"pos": pct([r["s1"] for r in pos]), "lodo": pct([r["s1"] for r in rows if r["kind"] == "lodo"]), "real": sorted(r["s1"] for r in real)}
    gates = {"F_hard(refuse zone)": lambda r: r["zone"] == "refuse", "F_hard+low": lambda r: r["zone"] in ("refuse", "low"),
             "F_scope_only": lambda r: not r["scope_ok"], "G_anchor_v1": lambda r: r["g_v1"], "G_anchor_v2(post-hoc)": lambda r: r["g_v2"],
             "F_hard OR G_v1": lambda r: r["zone"] == "refuse" or r["g_v1"]}
    out["gates"] = {n: {"false_flag_pos": frac(pos, f), "flag_lodo": frac([r for r in rows if r["kind"] == "lodo"], f), "flag_real_unans": frac(real, f)} for n, f in gates.items()}
    out["pos_flagged_by_F_hard"] = [(r["id"], r["s1"], r["scope_ok"]) for r in pos if r["zone"] == "refuse"]
    out["pos_flagged_by_G_v1"] = [r["id"] for r in pos if r["g_v1"]]
    json.dump({"summary": out, "rows": rows}, open(os.path.join(HERE, "r2_eval.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
