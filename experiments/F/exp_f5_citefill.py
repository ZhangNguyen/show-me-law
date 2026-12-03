r"""F-E5 (weakness 2 + 3): deterministic citation completion AFTER generation, 0 LLM. Applied to C's real LLM outputs.
Rules (fixed a priori, not fitted to the gold):
  A  appendix mapping: a cited ref that names a Phụ lục/Danh mục/Biểu/STT (or cites a doc with no article while the doc's
     answer-bearing text sits in an attachment) -> article := the main-body Điều that issues the attachment (tree.issue_dieu);
     the human-readable path (Phụ lục I › STT 4) is kept for display.
  F  fact grounding: every date / number+unit / quoted phrase in the answer is searched literally in the nodes of the
     documents the answer already cites (+ retrieved docs); if it occurs in <= 2 nodes, the Điều (+Khoản) of those nodes
     is added as a citation (this is what pulls the 'Điều hiệu lực' when the answer states an effective date).
Scored with scripts/eval/score.py + a citation-precision column (cited refs whose doc+Điều is in the gold).
Run: python C:\AI\LegalRAG\experiments\F\exp_f5_citefill.py
"""
import os, sys, json, re, glob
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tree as T
from common import load, split_of
sys.path.insert(0, r"C:\AI\LegalRAG\scripts\eval")
import score as S

TREES = {S.norm_doc(t["so_hieu"]): t for t in (T.parse(f) for f in glob.glob(r"C:\AI\LegalRAG\data\raw\*.docx"))}
APPX = re.compile(r"Phụ lục|PHỤ LỤC|Danh mục|DANH MỤC|Biểu|STT|Mục [IVX]|Phần [IVX]", re.I)
FACT = re.compile(r"(\d{1,2}/\d{1,2}/\d{4}|ngày \d{1,2} tháng \d{1,2} năm \d{4}|\d[\d.,]*\s*(?:ngày làm việc|ngày|tháng|năm|%|đồng|lần|người|giờ|m2|m3|km)|“[^”]{6,80}”|\"[^\"]{6,80}\")")

def khoan_of(node, needle):
    k = ""
    for l in node["lines"]:
        m = re.match(r"^(\d+)\.\s", l)
        if m: k = f"Khoản {m.group(1)}"
        if needle in T.flat(l): return k
    return ""

def complete(pred):
    cited = [dict(c) for c in pred.get("cited_refs", []) if isinstance(c, dict)]
    out = []
    for c in cited:  # rule A
        t = TREES.get(S.norm_doc(c.get("doc_number", "")))
        lab = f"{c.get('article', '')} {c.get('clause', '')}"
        if t and (APPX.search(lab) or not S.norm_part(c.get("article", ""))) and any(n["kind"] in ("appendix", "section") for n in t["nodes"]):
            if APPX.search(lab) or not t["main_dieus"] or True:
                c = {**c, "path": lab.strip(), "article": t["issue_dieu"], "clause": ""} if APPX.search(lab) else c
        out.append(c)
    docs = list(dict.fromkeys([S.norm_doc(c.get("doc_number", "")) for c in out] + [S.norm_doc(r["doc_number"]) for r in pred.get("retrieved_refs", [])[:5]]))
    facts = {T.flat(m.group(0)).strip("“”\"") for m in FACT.finditer(pred.get("answer", "") or "")}
    added = []
    for f in facts:  # rule F
        if len(f) < 4: continue
        hits = [(k, n) for k in docs if k in TREES for n in TREES[k]["nodes"]
                if n["kind"] in ("dieu", "section", "appendix", "footnote") and f in T.flat(n["text"])]
        if 0 < len(hits) <= 2:
            for k, n in hits:
                art = n["article"] or ""
                if not art: continue
                added.append({"doc_number": TREES[k]["so_hieu"], "article": art,
                              "clause": khoan_of(n, f) if n["kind"] == "dieu" else "", "via": "fact:" + f[:30]})
    keys = {(S.norm_doc(c["doc_number"]), S.norm_part(c.get("article", "")), S.norm_part(c.get("clause", ""))) for c in out}
    for a in added:
        k = (S.norm_doc(a["doc_number"]), S.norm_part(a["article"]), S.norm_part(a["clause"]))
        if k not in keys: out.append(a); keys.add(k)
    return {**pred, "cited_refs": out}

def precision(gold, preds):
    G = {g["id"]: {(S.norm_doc(r["doc_number"]), S.norm_part(r.get("article", ""))) for r in g["expected_context_refs"]} for g in gold}
    ok = tot = 0
    for p in preds:
        if p["id"] not in G or not G[p["id"]]: continue
        for c in p.get("cited_refs", []):
            tot += 1; k = (S.norm_doc(c.get("doc_number", "")), S.norm_part(c.get("article", "")))
            ok += k in G[p["id"]] or (k[0], "") in G[p["id"]]
    return round(ok / max(1, tot), 3), tot

def run(gold_name, pred_path):
    gold = load(gold_name); base = [json.loads(l) for l in open(pred_path, encoding="utf-8")]
    filled = [complete(p) for p in base]
    res = {}
    for grp in ("dev", "holdout", "all"):
        gg = [g for g in gold if grp == "all" or split_of(g) == grp]
        ids = {g["id"] for g in gg}
        b = [p for p in base if p["id"] in ids]; f = [p for p in filled if p["id"] in ids]
        rb, _ = S.score(gg, b); rf, _ = S.score(gg, f)
        res[grp] = {"n_answered": len(b),
                    "base": {m: round(rb["ALL"][m], 3) for m in ("cite_doc_art_any", "cite_doc_art_cov", "cite_doc_art_cl_cov")} | {"precision_doc_art": precision(gg, b)},
                    "filled": {m: round(rf["ALL"][m], 3) for m in ("cite_doc_art_any", "cite_doc_art_cov", "cite_doc_art_cl_cov")} | {"precision_doc_art": precision(gg, f)},
                    "per_cat_cov_base_to_filled": {c: (round(rb[c]["cite_doc_art_cov"], 2), round(rf[c]["cite_doc_art_cov"], 2)) for c in rb if c not in ("ALL", "unanswerable")}}
    return res, filled

if __name__ == "__main__":
    out = {}
    out["complex_C"], f1 = run("cx", r"C:\AI\LegalRAG\experiments\C\complex_pred_C.jsonl")
    out["v2_C_llm_norm"], f2 = run("v2", r"C:\AI\LegalRAG\experiments\C\exp3_pred_denseR_llm_norm.jsonl")
    with open(os.path.join(HERE, "f5_complex_pred_C_filled.jsonl"), "w", encoding="utf-8") as fh:
        for p in f1: fh.write(json.dumps(p, ensure_ascii=False) + "\n")
    json.dump(out, open(os.path.join(HERE, "f5_citefill.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))
