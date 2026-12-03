r"""Agent G round 1, exp G2 (no LLM): deterministic fixes applied AFTER generation, measured on the EXISTING LLM outputs
of debate-1 pipelines (C: experiments/C/complex_pred_C.jsonl, exp3_pred_denseR_llm_norm.jsonl; D: complex_pred_D.jsonl,
pred_D_norm.jsonl; read-only).  Rules were written from the brief's failure list (weakness 2 + 3), not from holdout rows.
  R1 appendix->issuing Điều: a citation whose article is blank/"Phụ lục..."/has STT in a doc that has Điều gets an extra
     ref to the Điều that issues the appendix (first Điều mentioning "kèm theo ... này"/"Phụ lục"; else Điều 1).
     The original appendix path is kept for display (số hiệu › Phụ lục I › STT 4).
  R2 effect Điều: if the question asks about time/validity (regex), every cited doc gets its "Hiệu lực thi hành" Điều
     (+ the Khoản that contains "hiệu lực", if numbered).
Also G2b: deterministic abstention signal (anchor check) on all questions: proper-name / name+number / OOV-latin anchors
of the question must occur in the text of the top-2 retrieved docs (dense, 1024d).  Reports correct-abstain and
false-abstain rates.  Unanswerable n=4 only -> indicative.
Run: set PYTHONDONTWRITEBYTECODE=1 & C:\AI\LegalRAG\experiments\C\.venv\Scripts\python.exe C:\AI\LegalRAG\experiments\G\g2_postproc.py
"""
import os, re, json, copy
import numpy as np
import common as G
S = G.S

TIME_Q = re.compile(r"ngày nào|từ ngày|từ khi nào|khi nào|bao giờ|hiệu lực|còn (áp dụng|hiệu lực|làm được)|đến khi|đến ngày|thời điểm|bỏ rồi|bãi bỏ|xoá bỏ|xóa bỏ|năm nào", re.I)
ISSUE = re.compile(r"(ban hành|công bố) kèm theo|kèm theo (Quyết định|Thông tư|Nghị định|Nghị quyết) này|Phụ lục", re.I)
EFF = re.compile(r"hiệu lực|thi hành", re.I)

def doc_units(c, k):
    return [u for u in dict.fromkeys(c.unit_of[i] for i in c.by_doc[k]) if not u[1].startswith("#")]

def utext(c, u): return "\n".join(c.body(i) for i in c.by_unit[u])

def issuing(c, k):
    us = doc_units(c, k)
    return next((u for u in us if ISSUE.search(utext(c, u))), us[0] if us else None)

def effect(c, k):
    for u in doc_units(c, k):
        title = c.texts[c.by_unit[u][0]].split("\n", 1)[0].split(" | ", 1)[-1]
        if EFF.search(title):
            kh = re.search(r"(?m)^(\d+)\.\s.*(hiệu lực|thi hành)", utext(c, u))
            return u, (f"Khoản {kh.group(1)}" if kh else "")
    return None, ""

def fix(c, q, p, r1=True, r2=True):
    p = copy.deepcopy(p); cites = p.get("cited_refs") or []; add = []
    for r in cites:
        k = c.short.get(S.norm_doc(r.get("doc_number", "")))
        if not k: continue
        art = (r.get("article") or "").strip()
        if r1 and (not art or not art.lower().startswith("điều") or "STT" in (r.get("clause") or "")):
            u = issuing(c, k)
            if u: add.append({"doc_number": r["doc_number"], "article": u[1], "clause": "", "_rule": "R1"})
    if r2 and TIME_Q.search(q["question"]):
        for dn in dict.fromkeys(r["doc_number"] for r in cites if r.get("doc_number")):
            k = c.short.get(S.norm_doc(dn))
            if not k: continue
            u, kh = effect(c, k)
            if u: add.append({"doc_number": dn, "article": u[1], "clause": kh, "_rule": "R2"})
    seen = {(S.norm_doc(r.get("doc_number", "")), S.norm_part(r.get("article", "")), S.norm_part(r.get("clause", ""))) for r in cites}
    for a in add:
        key = (S.norm_doc(a["doc_number"]), S.norm_part(a["article"]), S.norm_part(a["clause"]))
        if key not in seen: cites.append(a); seen.add(key)
    p["cited_refs"] = cites
    return p

def precision(gold, preds):
    """fraction of cited refs whose (doc, Điều) matches some gold ref (doc, Điều); over answerable questions."""
    P = {p["id"]: p for p in preds}; ok = tot = 0
    for g in gold:
        if not g["expected_context_refs"] or g["id"] not in P: continue
        gk = {(S.norm_doc(r["doc_number"]), S.norm_part(r["article"])) for r in g["expected_context_refs"]}
        for r in P[g["id"]].get("cited_refs") or []:
            tot += 1; ok += (S.norm_doc(r.get("doc_number", "")), S.norm_part(r.get("article", ""))) in gk
    return round(ok / max(1, tot), 3), tot

def run_fix(c, gold_path, pred_path, split=None):
    gold = G.load(gold_path); preds = G.load(pred_path); Gd = {g["id"]: g for g in gold}
    out = {}
    for name, (r1, r2) in {"raw": (False, False), "R1": (True, False), "R2": (False, True), "R1+R2": (True, True)}.items():
        fp = [fix(c, Gd[p["id"]], p, r1, r2) for p in preds if p["id"] in Gd]
        for sp in (["dev", "holdout"] if split else ["all"]):
            gs = [g for g in gold if not split or split[g["id"]] == sp]
            res, _ = S.score(gs, fp)
            a = res.get("ALL", {})
            out.setdefault(sp, {})[name] = {"n_scored(answerable)": a.get("n"), "art_any": round(a.get("cite_doc_art_any", 0), 3),
                                            "art_cov": round(a.get("cite_doc_art_cov", 0), 3), "cl_cov": round(a.get("cite_doc_art_cl_cov", 0), 3),
                                            "art_precision_proxy": precision(gs, fp)}
    return out

# ---------------- G2b abstention signal ----------------
ANCH = [re.compile(r"\b[A-ZĐ][\wÀ-ỹ]*(?:\s+[a-zà-ỹ]+)?\s+\d+\b"),  # "Quân y 103", "Ninh Thuận 1"
        re.compile(r"(?<![.?!]\s)(?<!^)\b(?:[A-ZĐ][a-zà-ỹđ]+\b[ ]?){2,}")]  # "Lai Châu", "Hà Nội" (not sentence-initial)
STOP_CAP = {"Nhà", "Tôi", "Mình", "Ở", "Theo", "Trong", "Công", "Gia", "Chồng", "Doanh", "Ngân", "Quy", "Hộ", "Nếu", "Đến", "Bầu", "Trường", "Hiện",
            "Ngoài", "Làm", "Bộ"}
# a doc reference ("Thông tư 16", "QĐ 779", "Mẫu 05") is resolved by the số-hiệu router, not an entity anchor
DOCWORD = re.compile(r"^(Thông tư|Nghị định|Quyết định|Nghị quyết|Luật|Bộ luật|QĐ|NĐ|TT|NQ|Mẫu|Điều|Khoản|Phụ lục|Chỉ thị|Công văn|Kế hoạch|TNDN|Đường bộ)(?=\s)")

def anchors(c, q):
    a = set()
    for rx in ANCH:
        for m in rx.finditer(q):
            s = m.group(0).strip()
            if s.split()[0] in STOP_CAP: s = " ".join(s.split()[1:])
            if len(s.split()) >= 2 and not DOCWORD.match(s) and not re.search(r"năm \d{4}$", s): a.add(s)
    vocab = VOCAB.setdefault("v", {w for t in c.full.values() for w in re.findall(r"\w+", t.lower())})
    a |= {w for w in re.findall(r"\w+", q) if re.fullmatch(r"[a-z]{4,}", w) and w not in vocab}  # OOV ascii words ("flycam")
    return a

VOCAB = {}
# 34 provinces/cities after the 2025 merger + common pre-merger names that still appear in questions
PROVINCES = {"Hà Nội", "Hồ Chí Minh", "TP.HCM", "Hải Phòng", "Đà Nẵng", "Huế", "Cần Thơ", "Lai Châu", "Điện Biên", "Sơn La",
             "Lạng Sơn", "Quảng Ninh", "Thanh Hóa", "Nghệ An", "Hà Tĩnh", "Cao Bằng", "Tuyên Quang", "Lào Cai", "Thái Nguyên",
             "Phú Thọ", "Bắc Ninh", "Hưng Yên", "Ninh Bình", "Quảng Trị", "Quảng Ngãi", "Gia Lai", "Khánh Hòa", "Lâm Đồng",
             "Đắk Lắk", "Đồng Nai", "Tây Ninh", "Vĩnh Long", "Đồng Tháp", "Cà Mau", "An Giang", "Quảng Bình", "Ninh Thuận"}

def gate(c, qs, Q, dims=1024):
    Md = c.M[:, :dims]; Md = Md / np.linalg.norm(Md, axis=1, keepdims=True)
    rows = []
    for q, qv in zip(qs, Q):
        qv = qv[:dims] / np.linalg.norm(qv[:dims]); sc = Md @ qv
        docs = list(dict.fromkeys(c.meta[i]["key"] for i in np.argsort(-sc)[:60]))[:2]
        txt = G.norm(" ".join(c.full[k] for k in docs)).lower()
        an = anchors(c, q["question"]); miss = sorted(x for x in an if G.norm(x).lower() not in txt)
        # v2 (POST-HOC, written after seeing cx_un_04): jurisdiction check. A province anchor must appear in the HEADER
        # (first 600 chars: issuing body) of the top doc when that doc is a local one (UBND/SGDĐT/...); else body text.
        local = [k for k in docs[:1] if re.search(r"UBND|SGDDT|SGDĐT", c.dk[k]["so_hieu"])]
        head = G.norm(" ".join(c.full[k][:600] for k in local)).lower()
        jmiss = sorted(x for x in an if local and x in PROVINCES and G.norm(x).lower() not in head)
        rows.append({"id": q["id"], "unans": not q["expected_context_refs"], "anchors": sorted(an), "missing": miss, "flag": bool(miss),
                     "jur_missing": jmiss, "flag_v2": bool(miss or jmiss), "top1_sim": round(float(sc.max()), 3)})
    return rows

def main():
    c = G.Corpus(); cx = G.load(G.CX); split = G.split_complex(cx); v2 = G.load(G.V2)
    E = r"C:\AI\LegalRAG\experiments"
    out = {"complex_C": run_fix(c, G.CX, E + r"\C\complex_pred_C.jsonl", split),
           "complex_D": run_fix(c, G.CX, E + r"\D\complex_pred_D.jsonl", split),
           "v2_C": run_fix(c, G.V2, E + r"\C\exp3_pred_denseR_llm_norm.jsonl"),
           "v2_D": run_fix(c, G.V2, E + r"\D\pred_D_norm.jsonl")}
    Qc, Qv = G.qemb("cx", [q["question"] for q in cx]), G.qemb("v2", [q["question"] for q in v2])
    rows = gate(c, cx, Qc) + gate(c, v2, Qv)
    un = [r for r in rows if r["unans"]]; an = [r for r in rows if not r["unans"]]
    out["abstain_gate"] = {"unanswerable_flagged": f'{sum(r["flag"] for r in un)}/{len(un)}',
                           "answerable_false_flag": f'{sum(r["flag"] for r in an)}/{len(an)}',
                           "v2_jurisdiction_unanswerable_flagged": f'{sum(r["flag_v2"] for r in un)}/{len(un)}',
                           "v2_jurisdiction_answerable_false_flag": f'{sum(r["flag_v2"] for r in an)}/{len(an)}',
                           "unanswerable_rows": un, "false_flags": [r for r in an if r["flag_v2"]],
                           "top1_sim_unans": [r["top1_sim"] for r in un],
                           "top1_sim_answerable_p5_p50": [round(float(np.percentile([r["top1_sim"] for r in an], p)), 3) for p in (5, 50)]}
    json.dump(out, open(os.path.join(G.HERE, "g2_postproc.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
