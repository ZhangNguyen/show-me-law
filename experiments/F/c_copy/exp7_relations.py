r"""Round-3 (Agent C): deterministic regex 'relations' table (effective date, replaces, repeals, amends, consolidates,
VBHN footnotes) over all 108 docs; evaluated on the 27 validity questions of v2: does the table contain the doc numbers
and dates that the gold answer states?  No API calls.
Run: python C:\AI\LegalRAG\experiments\C\exp7_relations.py
"""
import os, re, sys, json, glob, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r"C:\AI\LegalRAG\scripts\eval")
import exp1_bm25 as E, score as S

REF = re.compile(r"\d+\s*/\s*(?:\d{4}\s*/\s*)?(?:QH\d+|[A-ZĐa-zđСТ]+(?:\s*-\s*[A-ZĐa-zđ0-9СТ]+)+)")
DATE_LONG = re.compile(r"ngày\s+(\d{1,2})\s+tháng\s+(\d{1,2})\s+năm\s+(\d{4})")
DATE_SHORT = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
TYPES = [("repeals", re.compile(r"bãi bỏ|hết hiệu lực", re.I)), ("replaces", re.compile(r"thay thế", re.I)),
         ("amended_by", re.compile(r"được sửa đổi|sửa đổi, bổ sung bởi|được bổ sung", re.I)),
         ("continues", re.compile(r"tiếp tục (thực hiện|áp dụng)|chuyển tiếp", re.I)),
         ("effective", re.compile(r"có hiệu lực|hiệu lực thi hành|áp dụng từ|áp dụng kể từ", re.I))]

def dates(s):
    out = {f"{int(d)}/{int(m)}/{y}" for d, m, y in DATE_LONG.findall(s)} | {f"{int(d)}/{int(m)}/{y}" for d, m, y in DATE_SHORT.findall(s)}
    if re.search(r"(kể )?từ ngày ký", s): out.add("ký")
    return out

def relations(text, self_key):
    """One pass over lines. Header block (before first 'Điều 1.') of a VBHN = consolidation list; '[n]' lines = footnotes."""
    rels, first_dieu, cur = [], None, ""  # pending: relation types inherited by list items after "...sau:"
    lines = text.split("\n"); pending = set()
    issue = next((dates(l) for l in lines[:15] if DATE_LONG.search(l)), set())  # header date = ngày ký
    for i, l in enumerate(lines):
        m = E.DIEU_RE.match(l)
        if m:
            cur = f"Điều {m.group(1)}"; first_dieu = first_dieu or i; pending = set()
        zone = "header" if first_dieu is None else ("footnote" if re.match(r"^\[\d+\]", l) else "body")
        is_item = bool(re.match(r"^([a-zđ]\)|[-+–]|\d+\.)\s*", l))
        if not is_item and not m: pending = set()
        line_hit = {t for t, rx in TYPES if rx.search(l)}
        if m and line_hit & {"repeals", "replaces"}: pending = line_hit  # Điều title "Bãi bỏ ..." introduces its Khoản list
        for sent in re.split(r"(?<=[.;:])\s+", l):
            if zone == "header" and sent.startswith("Căn cứ"): continue  # legal basis, not a status relation
            hit = {t for t, rx in TYPES if rx.search(sent)}
            if not hit and REF.search(sent): hit = line_hit & {"repeals", "replaces"}  # "...TT số X; Điều 2 TT Y hết hiệu lực"
            if hit and sent.rstrip().endswith(":"): pending = hit  # list intro: "thay thế các Quyết định sau:"
            for t, rx in TYPES:
                if t in hit or (is_item and t in pending) or (zone == "header" and "VBHN" in self_key and t == "amended_by" and REF.search(sent)):
                    found = REF.findall(sent)
                    if is_item and t in pending and t not in hit: found = found[:1]  # list item: its own subject only, not refs in its title
                    refs = {S.norm_doc(r) for r in found} - {S.norm_doc(self_key)}
                    ds = dates(sent) | (issue if "ký" in dates(sent) else set())
                    if refs or ds: rels.append({"type": t, "zone": zone, "dieu": cur, "refs": sorted(refs), "dates": sorted(ds), "src": sent[:220]})
    return rels

def gold_facts(gt, self_key):
    refs = {S.norm_doc(r) for r in REF.findall(gt)} - {S.norm_doc(self_key)}
    return refs, dates(gt.replace("từ ngày ký", "từ ngày ký")) | ({"ký"} if "ngày ký" in gt else set())

def main():
    t0 = time.perf_counter(); table = {}
    for f in sorted(glob.glob(E.RAW + r"\*.docx")):
        text = E.extract(f); d = E.parse_doc(os.path.basename(f), text)
        table[S.norm_doc(d["so_hieu"])] = relations(text, d["so_hieu"])
    build_s = time.perf_counter() - t0
    n_edges = sum(len(v) for v in table.values()); docs_with = sum(1 for v in table.values() if v)
    gold = [json.loads(l) for l in open(r"C:\AI\LegalRAG\data\eval\legal_benchmark_v2.jsonl", encoding="utf-8")]
    gold = [g for g in gold if g["category"] == "validity"]
    per, R = [], {"ref_hit": 0, "ref_tot": 0, "date_hit": 0, "date_tot": 0, "q_full": 0}
    for g in gold:
        key = S.norm_doc(g["expected_context_refs"][0]["doc_number"])
        grefs, gdates = gold_facts(g["ground_truth"], g["expected_context_refs"][0]["doc_number"])
        rel = table.get(key, [])
        xrefs = {r for x in rel for r in x["refs"]}; xdates = {d for x in rel for d in x["dates"]}
        hr, hd = grefs & xrefs, gdates & xdates
        R["ref_hit"] += len(hr); R["ref_tot"] += len(grefs); R["date_hit"] += len(hd); R["date_tot"] += len(gdates)
        full = hr == grefs and hd == gdates; R["q_full"] += full
        # precision proxy: question asks for the list of replaced/repealed docs -> gold list is complete
        if re.search(r"thay thế|bãi bỏ|hết hiệu lực", g["question"]) and grefs:
            xr = {r for x in rel if x["type"] in ("repeals", "replaces") and x["zone"] == "body" for r in x["refs"]}
            R["rr_pred"] = R.get("rr_pred", 0) + len(xr); R["rr_ok"] = R.get("rr_ok", 0) + len(xr & grefs)
            if xr - grefs: R.setdefault("rr_extra", []).append((g["id"], sorted(xr - grefs)))
        per.append({"id": g["id"], "full": full, "miss_refs": sorted(grefs - xrefs), "miss_dates": sorted(gdates - xdates),
                    "n_rel_rows_doc": len(rel)})
    out = {"build_s_all_108": round(build_s, 2), "relation_rows": n_edges, "docs_with_rows": docs_with,
           "validity_n": len(gold), "ref_recall": f'{R["ref_hit"]}/{R["ref_tot"]}', "date_recall": f'{R["date_hit"]}/{R["date_tot"]}',
           "questions_all_facts_found": f'{R["q_full"]}/{len(gold)}',
           "repeal_replace_precision_proxy": f'{R.get("rr_ok", 0)}/{R.get("rr_pred", 0)}', "rr_extra": R.get("rr_extra", []), "misses": [p for p in per if not p["full"]]}
    assert dates("có hiệu lực từ ngày 01 tháng 4 năm 2026") == {"1/4/2026"} and "ký" in dates("có hiệu lực kể từ ngày ký")
    json.dump({"summary": out, "table": table}, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "exp7_relations.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
