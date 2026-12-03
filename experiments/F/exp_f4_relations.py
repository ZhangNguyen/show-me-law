r"""F-E4 (weakness 5): typed, zone-restricted relation extraction ("strict") vs C's regex table (exp7, precision ~55%).
Strict rules (subject S = this doc; every edge keeps its source line):
  R1 VBHN header list "X được sửa đổi, bổ sung bởi: 1. <amender> ..."  -> amended_by(base, amender) + consolidates(S, base)
  R2 main-body final/effect Điều, sentence with thay thế|bãi bỏ|hết hiệu lực + số hiệu, no "cụm từ", not "Căn cứ" -> S replaces/repeals ref
  R3 trích yếu "BÃI BỎ ..." -> list items of the operative Điều: S repeals first ref of the item
  R4 trích yếu / Điều 1 title "Sửa đổi, bổ sung ... <ref>" -> S amends ref
  R5 VBHN footnote "[n] ... được sửa đổi/bổ sung/bãi bỏ/thay thế theo quy định tại ... <ref>" -> node amended_by ref (Điều-level)
Anything else C's regex finds -> 'candidate' queue (LLM verify once at ingest / human review).
Outputs f4_relations.json with: counts, recall of gold refs (v2 validity + complex validity_reasoning), a seeded random sample
for manual precision labelling (labels are filled in f4_labels.json by hand).  No API.
Run: python C:\AI\LegalRAG\experiments\F\exp_f4_relations.py
"""
import os, sys, json, re, glob, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tree as T
from common import load
sys.path.insert(0, os.path.join(HERE, "c_copy")); sys.path.insert(0, r"C:\AI\LegalRAG\scripts\eval")
import exp7_relations as R7, score as S, exp1_bm25 as E

REF = R7.REF
def refs(s, self_no): return [S.norm_doc(r) for r in REF.findall(s) if S.norm_doc(r) != S.norm_doc(self_no)]
EFFECT = re.compile(r"hiệu lực|thi hành|chuyển tiếp|bãi bỏ|thay thế", re.I)
PARTIAL = re.compile(r"\b(Điều|điều|khoản|Khoản|điểm|Điểm|Chương|chương|Mục|mục|Mẫu|mẫu|Phụ lục|phụ lục|thủ tục|số thứ tự|STT|phần|Phần|danh mục|Danh mục)\b")

def strict(d):
    so = d["so_hieu"]; out = []; pre = d["nodes"][0]["lines"]
    upper = [l for l in pre[:15] if l.isupper() and len(l) > 8]
    ty = " ".join(upper)
    def add(rule, typ, obj, src, subj=None, node=""):
        # v2: scope = partial when a sub-unit (Điều/khoản/Mẫu/TTHC/STT...) is named before the doc ref
        pre_ref = src.split(next((r for r in REF.findall(src)), "\0"))[0]
        scope = "partial" if PARTIAL.search(pre_ref) or rule == "R5" or typ == "amends" else "whole"
        if obj: out.append({"rule": rule, "type": typ, "scope": scope, "subj": subj or S.norm_doc(so), "obj": obj, "node": node,
                            "src": src[:260], "dates": sorted(R7.dates(src))})
    # R1
    if d["is_vbhn"]:
        base = None
        for l in pre:
            if l.startswith("Căn cứ"): break
            if re.search(r"được sửa đổi, bổ sung bởi|được sửa đổi bởi|được bổ sung bởi", l):
                rs = refs(l, so); base = rs[0] if rs else None
                if base: add("R1", "consolidates", base, l)
            elif base and re.match(r"^\d+\.\s", l):
                rs = refs(l, so)
                if rs: add("R1", "amended_by", rs[0], l, subj=base)
    # R2: final / effect Điều of the main body
    main = [n for n in d["nodes"] if n["kind"] == "dieu" and n["sub"] is None]
    subs = {}
    for n in d["nodes"]:
        if n["kind"] == "dieu" and n["sub"]: subs.setdefault(n["sub"], []).append(n)
    finals = [n for grp in [main] + list(subs.values()) for n in grp
              if EFFECT.search(n["lines"][0]) or n is grp[-1] or (len(grp) > 1 and n is grp[-2])]
    for n in finals:
        pending, item_rx = None, None
        for l in n["lines"]:
            if pending and item_rx.match(l):  # list item under "... bãi bỏ/thay thế ... sau:"
                rs = refs(l, so)
                if rs: add("R2", pending, rs[0], l, node=n["article"])
                continue
            pending = None
            if l.rstrip().endswith(":") and "cụm từ" not in l:
                pending = "replaces" if re.search(r"thay thế", l, re.I) else ("repeals" if re.search(r"bãi bỏ|hết hiệu lực", l, re.I) else None)
                # v2: a numbered intro ("7. ... bãi bỏ ... tại:") owns only lettered/dashed items; next "8." closes it
                item_rx = re.compile(r"^([a-zđ]\)|-|\+)\s*") if re.match(r"^\d+\.", l) else re.compile(r"^(\d+\.|[a-zđ]\)|-|\+)\s*")
            for sent in re.split(r"(?<=[.;])\s+", l):
                if "cụm từ" in sent or sent.startswith("Căn cứ") or re.search(r"được (sửa đổi|thay thế|bãi bỏ)[^.;]*bởi", sent): continue
                # v2: announcing abolished admin procedures is not a doc repeal; amendment history ("đã được sửa đổi") is not ours
                if re.search(r"thủ tục hành chính", sent) and re.search(r"[Cc]ông bố", sent): continue
                if re.search(r"đã được sửa đổi|[Ss]ửa đổi, bổ sung, bãi bỏ", sent): continue
                t = "replaces" if re.search(r"thay thế", sent, re.I) else ("repeals" if re.search(r"bãi bỏ|hết hiệu lực", sent, re.I) else None)
                if t:
                    for r in refs(sent, so): add("R2", t, r, sent, node=n["article"])
    # R3
    if re.search(r"\bBÃI BỎ\b", ty):
        for n in main[:2]:
            for l in n["lines"][1:]:
                if re.match(r"^(\d+\.|[a-zđ]\)|-)\s*", l):
                    rs = refs(l, so)
                    if rs: add("R3", "repeals", rs[0], l, node=n["article"])
    # R4
    if re.search(r"SỬA ĐỔI|BỔ SUNG", ty):
        for r in refs(ty, so)[:1]: add("R4", "amends", r, ty)  # v2: later refs in the title describe the amended doc
        if main and re.search(r"[Ss]ửa đổi|[Bb]ổ sung", main[0]["lines"][0]):
            for r in refs(main[0]["lines"][0], so): add("R4", "amends", r, main[0]["lines"][0], node="Điều 1")
    # R5
    if d["is_vbhn"]:
        for n in d["nodes"]:
            if n["kind"] == "footnote" and re.search(r"được (sửa đổi|bổ sung|bãi bỏ|thay thế)[^.]*theo quy định tại", n["text"]):
                typ = "repealed_by" if "bãi bỏ" in n["text"][:120] else "amended_by"
                for r in refs(n["text"], so)[:1]: add("R5", typ, r, n["text"], subj=S.norm_doc(so) + "#" + (n["article"] or "?"), node=n["article"])
    # de-dup
    seen, ded = set(), []
    for e in out:
        k = (e["rule"], e["type"], e["subj"], e["obj"], e["node"])
        if k not in seen: seen.add(k); ded.append(e)
    return ded

def main():
    files = sorted(glob.glob(r"C:\AI\LegalRAG\data\raw\*.docx"))
    trees = {S.norm_doc(T.parse(f)["so_hieu"]): T.parse(f) for f in files}
    edges = {k: strict(d) for k, d in trees.items()}
    c_table = {S.norm_doc(k): v for k, v in json.load(open(r"C:\AI\LegalRAG\experiments\C\exp7_relations.json", encoding="utf-8"))["table"].items()}
    n_strict = sum(len(v) for v in edges.values())
    n_c = sum(len(r["refs"]) for v in c_table.values() for r in v if r["type"] != "effective")
    # candidates = C regex (doc, ref) pairs of status types not covered by strict edges of that doc
    cand = 0
    for k, v in c_table.items():
        have = {e["obj"] for e in edges.get(k, [])} | {e["subj"] for e in edges.get(k, [])}
        cand += len({r for x in v if x["type"] in ("repeals", "replaces", "amended_by") for r in x["refs"]} - have)
    # recall of gold doc refs (doc numbers named in the gold answer) -- same proxy as C's exp7
    rec = {}
    for setname, cat in (("v2", "validity"), ("cx", "validity_reasoning")):
        hit = tot = 0; miss = []
        for g in load(setname):
            if g["category"] != cat: continue
            key = S.norm_doc(g["expected_context_refs"][0]["doc_number"])
            grefs, _ = R7.gold_facts(g["ground_truth"], g["expected_context_refs"][0]["doc_number"])
            mine = {e["obj"] for e in edges.get(key, [])} | {e["subj"].split("#")[0] for e in edges.get(key, [])}
            mine |= {e["obj"] for k2, es in edges.items() for e in es if e["subj"].split("#")[0] == key or e["obj"] == key} | \
                    {e["subj"].split("#")[0] for es in edges.values() for e in es if e["obj"] == key}
            h = grefs & mine; hit += len(h); tot += len(grefs)
            if grefs - mine: miss.append((g["id"], sorted(grefs - mine)))
        rec[setname] = {"gold_refs_found": f"{hit}/{tot}", "missing": miss}
    allr = [e | {"doc": k} for k, v in edges.items() for e in v]
    v1 = {e["src"] for e in json.load(open(os.path.join(HERE, "f4_sample_v1.json"), encoding="utf-8"))} if os.path.exists(os.path.join(HERE, "f4_sample_v1.json")) else set()
    random.Random(11).shuffle(allr)
    sample = [e for e in allr if e["src"][:230] not in {x[:230] for x in v1}][:30]  # fresh sample for v2 (v1 sample was used to find bugs)
    from collections import Counter
    out = {"strict_edges": n_strict, "by_rule": Counter(e["rule"] for e in allr), "by_type": Counter(e["type"] for e in allr),
           "c_regex_status_refs": n_c, "candidates_for_llm_or_human_queue": cand, "recall_gold_refs": rec,
           "sample_for_manual_labels": [{"i": i, **{k: e[k] for k in ("doc", "rule", "type", "scope", "subj", "obj", "node", "src")}} for i, e in enumerate(sample)]}
    json.dump({"summary": out, "edges": edges}, open(os.path.join(HERE, "f4_relations.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "sample_for_manual_labels"}, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
