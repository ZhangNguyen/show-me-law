"""Score a system's output against legal_benchmark_v2.jsonl (stdlib only).

Usage:  python score.py --gold data/eval/legal_benchmark_v2.jsonl --pred out.jsonl [--ks 1,3,5,10] [--json]

PRED FORMAT (jsonl, one line per question; lines with unknown id are ignored, missing ids score 0):
  {"id": "nodoc_001",
   "answer": "free text (not scored here)",
   "cited_refs":    [{"doc_number": "28/VBHN-VPQH", "article": "Điều 9", "clause": "Khoản 1", "point": ""}],
   "retrieved_refs":[{"doc_number": "...", "article": "...", "clause": "", "point": ""}, ...]}   # ranked, best first
  article/clause/point may be "Điều 9" / "9" / "" ; clause/point optional.

GOLD: expected_context_refs [{doc_number, article, clause, point}] + category.

METRICS (per category and ALL, macro over questions):
  Citation (cited_refs vs gold refs), a gold ref is "matched" at a level if some cited ref agrees on every field the
  gold ref specifies (blank gold field = not required) at that level:
    cite_doc          : doc_number only
    cite_doc_art      : doc_number + article
    cite_doc_art_cl   : doc_number + article + clause
  each reported as *_any (>=1 gold ref matched; 1/0) and *_cov (fraction of gold refs matched).
  Retrieval (retrieved_refs, ranked): recall@k at doc level and doc+article level = fraction of DISTINCT gold targets
  (doc, or (doc,article)) present in the top-k retrieved refs. Gold ref with blank article is a doc-only target at the
  doc+article level.  `point` is not scored.
UNANSWERABLE (gold expected_context_refs == []): scored only as abstain_no_cite = 1 if the prediction exists and has
  no cited_refs, else 0; reported in its own category and excluded from ALL.
NORMALISATION of doc_number: NFKC, Cyrillic look-alikes -> Latin, Đ/đ -> D, strip diacritics, upper-case, remove
  spaces, drop a "/YYYY" year segment ("10/2026/NQ-CP" == "10/NQ-CP" == "10/nq-cp").  Article/clause/point: digits+letter
  suffix only ("Điều 2a." -> "2a", "Khoản 1" -> "1", "Điểm đ" -> "d").
"""
import argparse, json, re, sys, unicodedata
from collections import defaultdict

_CYR = str.maketrans("САВЕНКМОРТХсаеорхукв", "CABEHKMOPTXcaeopxykb")  # shortcut: only common look-alikes
def _strip(s):
    s = unicodedata.normalize("NFKC", s or "").translate(_CYR).replace("Đ", "D").replace("đ", "d")
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
def norm_doc(s):
    s = re.sub(r"\s+", "", _strip(s).upper())
    return re.sub(r"/(19|20)\d\d(?=/)", "", s)
def norm_part(s):
    # first label wins: "Khoản 1, Điểm b" -> "1" (end-anchored match used to return "b")
    m = re.search(r"\b([0-9]+[a-z]?|[a-z])\b", _strip(s).lower()) if s else None
    return m.group(1) if m else ""

def _key(r):
    return (norm_doc(r.get("doc_number", "")), norm_part(r.get("article", "")), norm_part(r.get("clause", "")))

def _match(g, p, level):
    """g, p are keys; level 1=doc, 2=doc+art, 3=doc+art+clause. Blank gold fields are not required."""
    return all(g[i] == p[i] for i in range(level) if g[i] or i == 0)

def _targets(gold_keys, level):
    return list(dict.fromkeys(tuple(g[:level]) + (("",) * (3 - level)) for g in gold_keys))

def score_item(gold_refs, cited, retrieved, ks):
    gk = [_key(r) for r in gold_refs]; ck = [_key(r) for r in cited]; rk = [_key(r) for r in retrieved]
    out = {}
    for name, lvl in (("cite_doc", 1), ("cite_doc_art", 2), ("cite_doc_art_cl", 3)):
        m = [any(_match(g, c, lvl) for c in ck) for g in gk]
        out[name + "_any"] = float(any(m)); out[name + "_cov"] = sum(m) / len(m)
    for name, lvl in (("doc", 1), ("doc_art", 2)):
        tg = _targets(gk, lvl)
        for k in ks:
            top = rk[:k]
            out[f"recall@{k}_{name}"] = sum(any(_match(t, p, lvl) for p in top) for t in tg) / len(tg)
    return out

def load(path):
    return [json.loads(l) for l in open(path, encoding="utf8") if l.strip()]

def score(gold, pred, ks=(1, 3, 5, 10)):
    P = {p["id"]: p for p in pred}
    per = defaultdict(list); missing = []
    for g in gold:
        p = P.get(g["id"])
        if p is None: missing.append(g["id"])
        if not g["expected_context_refs"]:  # unanswerable: only abstention (no cited refs) is scored; kept out of ALL
            per[g.get("category", "")].append({"abstain_no_cite": float(p is not None and not p.get("cited_refs"))})
            continue
        s = score_item(g["expected_context_refs"], (p or {}).get("cited_refs", []), (p or {}).get("retrieved_refs", []), ks)
        per[g.get("category", "")].append(s); per["ALL"].append(s)
    res = {}
    for c, lst in per.items():
        res[c] = {"n": len(lst), **{m: sum(s[m] for s in lst) / len(lst) for m in lst[0]}}
    return res, missing

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--gold", required=True); ap.add_argument("--pred", required=True)
    ap.add_argument("--ks", default="1,3,5,10"); ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    res, missing = score(load(a.gold), load(a.pred), tuple(int(x) for x in a.ks.split(",")))
    if a.json: print(json.dumps({"results": res, "missing_ids": missing}, ensure_ascii=False, indent=1)); return
    for c, r in sorted(res.items(), key=lambda x: (x[0] == "ALL", x[0])):
        print(f"== {c} (n={r['n']})")
        for m in r:
            if m != "n": print(f"   {m:24s} {r[m]:.3f}")
    if missing: print(f"missing predictions: {len(missing)} ids (scored 0)")

if __name__ == "__main__":
    main()
