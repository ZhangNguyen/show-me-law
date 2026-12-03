r"""F-E3 (weakness 4): retrieval-level abstention gate, 0 LLM.
Positives  = answerable questions (v2 68 + complex 27).
Negatives  = (a) the 4 real unanswerable complex questions; (b) leave-gold-docs-out (LODO): every answerable question
             re-run with its gold documents removed from the corpus (label noise possible if another doc also answers).
Signals    = s1 (best dense chunk cosine), cov (idf-weighted share of question uni/bi-grams found in the P5 context;
             terms absent from the whole corpus count with max idf), cov_top (same, top-1 doc full text).
Rule       = abstain if s1 < A or cov < B. (A, B) chosen on DEV (max true-refusal s.t. false-refusal <= 5%); HOLDOUT untouched.
Run: python C:\AI\LegalRAG\experiments\F\exp_f3_abstain.py
"""
import os, sys, json, math, re
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import exp_f2_context as F
from common import load, split_of, qemb, E
sys.path.insert(0, r"C:\AI\LegalRAG\scripts\eval")
import score as S

def coverage(W, q, ctx):
    N = len(W.nidx.dl); terms = set(E.toks(q)); have = set(E.toks(ctx))
    w = {t: math.log(1 + N / (1 + len(W.nidx.post.get(t, ())))) for t in terms}
    return sum(v for t, v in w.items() if t in have) / max(1e-9, sum(w.values()))

# 34 provinces after the 2025 merger + pre-merger names -> new province (deterministic scope check, no tuning)
NEW = ["Hà Nội", "Huế", "Lai Châu", "Điện Biên", "Sơn La", "Lạng Sơn", "Quảng Ninh", "Thanh Hóa", "Nghệ An", "Hà Tĩnh",
       "Cao Bằng", "Tuyên Quang", "Lào Cai", "Thái Nguyên", "Phú Thọ", "Bắc Ninh", "Hưng Yên", "Hải Phòng", "Ninh Bình",
       "Quảng Trị", "Đà Nẵng", "Quảng Ngãi", "Gia Lai", "Khánh Hòa", "Lâm Đồng", "Đắk Lắk", "Hồ Chí Minh", "Đồng Nai",
       "Tây Ninh", "Cần Thơ", "Vĩnh Long", "Đồng Tháp", "Cà Mau", "An Giang"]
OLD = {"Hà Giang": "Tuyên Quang", "Yên Bái": "Lào Cai", "Bắc Kạn": "Thái Nguyên", "Vĩnh Phúc": "Phú Thọ", "Hòa Bình": "Phú Thọ",
       "Bắc Giang": "Bắc Ninh", "Thái Bình": "Hưng Yên", "Hải Dương": "Hải Phòng", "Hà Nam": "Ninh Bình", "Nam Định": "Ninh Bình",
       "Quảng Bình": "Quảng Trị", "Quảng Nam": "Đà Nẵng", "Kon Tum": "Quảng Ngãi", "Bình Định": "Gia Lai", "Ninh Thuận": "Khánh Hòa",
       "Đắk Nông": "Lâm Đồng", "Bình Thuận": "Lâm Đồng", "Phú Yên": "Đắk Lắk", "Bình Dương": "Hồ Chí Minh",
       "Bà Rịa": "Hồ Chí Minh", "Vũng Tàu": "Hồ Chí Minh", "Bình Phước": "Đồng Nai", "Long An": "Tây Ninh", "Sóc Trăng": "Cần Thơ",
       "Hậu Giang": "Cần Thơ", "Bến Tre": "Vĩnh Long", "Trà Vinh": "Vĩnh Long", "Tiền Giang": "Đồng Tháp", "Bạc Liêu": "Cà Mau",
       "Kiên Giang": "An Giang", "TP.HCM": "Hồ Chí Minh", "TP. HCM": "Hồ Chí Minh", "Sài Gòn": "Hồ Chí Minh", "Thừa Thiên Huế": "Huế"}
def _k(s): return " " + " ".join(re.sub(r"[\W_]+", " ", S._strip(s).lower()).split()) + " "  # accent/punct insensitive
ALIAS = {_k(k): v for k, v in {**{p: p for p in NEW}, **OLD}.items()}
def provinces(text):
    t = _k(text or ""); return {v for k, v in ALIAS.items() if k in t}
def doc_province(W, k):
    head = " ".join(W.trees[k]["nodes"][0]["lines"][:3]).upper()
    if not ("ỦY BAN NHÂN DÂN" in head or "HỘI ĐỒNG NHÂN DÂN" in head): return None  # national doc: any province in scope
    return provinces(head.split("CỘNG HÒA")[0]) or {"?"}

def scope_ok(W, q, docs):
    qp = provinces(q)
    if not qp: return True
    for k in docs:
        dp = doc_province(W, k)
        if dp is None or dp & qp or dp == {"?"}: return True
    return False

def signals(W, q, qv, exclude=frozenset()):
    ctx, info = F.contexts(W, q, qv, F.DEFAULT, exclude)
    top1 = max(info["docbest"], key=info["docbest"].get)
    return {"s1": info["s1"], "cov": coverage(W, q, ctx["P5"]), "cov_top": coverage(W, q, W.full[top1]),
            "scope_ok": scope_ok(W, q, info["sel2"])}

def main():
    W = F.World(); Q = qemb(); rows = []
    for name in ("v2", "cx"):
        for g in load(name):
            sp = split_of(g)
            if not g["expected_context_refs"]:
                rows.append({"id": g["id"], "split": sp, "y": 0, "kind": "real_unans", **signals(W, g["question"], Q[g["id"]])}); continue
            rows.append({"id": g["id"], "split": sp, "y": 1, "kind": "pos", **signals(W, g["question"], Q[g["id"]])})
            gold_keys = {k for k in W.allkeys if S.norm_doc(k) in {S.norm_doc(r["doc_number"]) for r in g["expected_context_refs"]}}
            if gold_keys:
                rows.append({"id": g["id"] + "#lodo", "split": sp, "y": 0, "kind": "lodo", **signals(W, g["question"], Q[g["id"]], frozenset(gold_keys))})
    def rates(rr, A, B, scope=True):
        ab = [r for r in rr if r["s1"] < A or r["cov"] < B or (scope and not r["scope_ok"])]
        pos = [r for r in rr if r["y"] == 1]; neg = [r for r in rr if r["y"] == 0]
        return {"false_refusal": f"{sum(r in ab for r in pos)}/{len(pos)}", "true_refusal": f"{sum(r in ab for r in neg)}/{len(neg)}",
                "real_unans_refused": f"{sum(r in ab for r in neg if r['kind']=='real_unans')}/{sum(r['kind']=='real_unans' for r in neg)}",
                "fr": sum(r in ab for r in pos) / max(1, len(pos)), "tr": sum(r in ab for r in neg) / max(1, len(neg))}
    dev = [r for r in rows if r["split"] == "dev"]; hold = [r for r in rows if r["split"] == "holdout"]
    best = None
    for A in np.arange(0.30, 0.70, 0.01):
        for B in np.arange(0.0, 0.95, 0.025):
            m = rates(dev, A, B)
            if m["fr"] <= 0.05 and (best is None or m["tr"] > best[0]["tr"]): best = (m, round(float(A), 2), round(float(B), 3))
    A, B = best[1], best[2]
    single = {}
    for nm, fn in (("s1_only", lambda a: (a, 0)), ("cov_only", lambda b: (0, b))):
        bb = None
        for v in np.arange(0, 0.95, 0.01):
            m = rates(dev, *fn(v))
            if m["fr"] <= 0.05 and (bb is None or m["tr"] > bb[0]["tr"]): bb = (m, round(float(v), 2))
        single[nm] = {"param": bb[1], "dev": bb[0], "holdout": rates(hold, *fn(bb[1]))}
    def dist(kind, key):
        v = [r[key] for r in rows if r["kind"] == kind]; return [round(float(np.percentile(v, p)), 3) for p in (5, 25, 50, 75, 95)]
    out = {"n": {k: sum(r["kind"] == k for r in rows) for k in ("pos", "lodo", "real_unans")},
           "dist_p5_25_50_75_95": {f"{k}.{s}": dist(k, s) for k in ("pos", "lodo", "real_unans") for s in ("s1", "cov")},
           "chosen_on_dev": {"A_s1": A, "B_cov": B}, "dev": rates(dev, A, B), "holdout": rates(hold, A, B), "holdout_without_scope": rates(hold, A, B, False), "dev_without_scope": rates(dev, A, B, False), "scope_only": {"dev": rates(dev, 0, 0), "holdout": rates(hold, 0, 0)}, "single_signal": single,
           "real_unans": [r for r in rows if r["kind"] == "real_unans"],
           "holdout_false_refusals": [r for r in hold if r["y"] == 1 and (r["s1"] < A or r["cov"] < B)]}
    json.dump({"summary": out, "rows": rows}, open(os.path.join(HERE, "f3_abstain.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
