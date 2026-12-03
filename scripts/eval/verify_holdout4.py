"""Build + verify data/eval/holdout4_blind.jsonl from items_holdout4.py (copy of verify_holdout3.py).

Holdout4 additions over holdout3:
  7. old benchmarks also include holdout3 (6 old sets: 25/v2/complex/holdout/holdout2/holdout3) for ref, segment and
     question reuse;
  8. every id starts with 'h4_'; category counts must equal EXPECTED; at most 4 items per source document;
  9. no question contains a document number pattern (e.g. '12/2026/...', '423/QĐ-...');
 10. paraphrase: synonym_pairs [question term, document term]; the question term must occur in the question and the
     document term in one of the item's source files; >= 10 paraphrase items must carry >= 1 pair.
(Original holdout3 header follows.)

Run: python verify_holdout4.py [--build]
  --build : (re)write the jsonl from items_holdout4.py, then verify it.
Writes verify_report_holdout4.txt and holdout4_evidence.jsonl (one line per excerpt segment incl. Điều/Khoản/Điểm found).
Holdout3 additions over holdout2:
  5. clause/point check (second pass on Khoản/Điểm): for a non-zone segment, the Khoản is the last line '^N. ' and the
     Điểm the last line '^x) ' between the 'Điều' heading and the segment; the found Khoản must be a gold Khoản of that
     Điều (or the gold ref is article-level), the found Điểm must match a gold Điểm of that Khoản when gold names one;
     every gold ref that names a Khoản must be evidenced by >= 1 segment found in that Khoản (non-zone refs only).
  6. no gold ref (doc, Điều, Khoản) already used by 25/v2/complex/holdout/holdout2; an article-level new ref clashes with any
     old ref of that Điều (an old article-level ref does not block a new, more specific Khoản; segment reuse is check 4).
Differences vs verify_complex.py: refs may carry extras (appendix/row/section); DOCS may override year; a line
containing '(Kèm theo' / '(Ban hành kèm theo' anywhere (attached Kế hoạch/Phụ lục header) also opens a zone;
extra check 4 = no excerpt segment / question reused from legal_benchmark_complex.jsonl or legal_benchmark_v2.jsonl.
Checks (report -> data/eval/verify_report_holdout.txt):
  1. every source_excerpt segment (split ' | ') occurs, after NFC + NBSP/whitespace normalisation, in one of the item's
     source files; every listed source file contributes >= 1 segment;
  2. article match: the 'Điều N.' heading that precedes the segment (last line starting 'Điều N.' before it) must be an
     article of a gold ref for that doc.  Skipped (reported as zone) when a line between that heading and the segment
     is an appendix/annex/footnote line (PHỤ LỤC / DANH MỤC / '(Kèm theo' / '[n]'), or the doc has no 'Điều' at all
     and the gold article is blank;
  3. unanswerable: expected_context_refs == [], and each 'absent' keyword occurs in 0 of the 108 files ('near'
     keywords are listed with their files, to show the near-miss content that does exist).
Exit code 1 if any check fails.
"""
import json, re, sys, os, unicodedata
sys.path.insert(0, os.path.dirname(__file__))
from extract import extract, norm
from score import norm_doc
from items_holdout4 import ITEMS, DOCS

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
RAW = os.path.join(ROOT, "data", "raw"); OUT = os.path.join(ROOT, "data", "eval")
JSONL = os.path.join(OUT, "holdout4_blind.jsonl"); REPORT = os.path.join(OUT, "verify_report_holdout4.txt")
EVID = os.path.join(OUT, "holdout4_evidence.jsonl")
OLD = [os.path.join(OUT, f) for f in ("legal_benchmark_complex.jsonl", "legal_benchmark_v2.jsonl", "holdout_blind.jsonl", "legal_benchmark_25.jsonl", "holdout2_blind.jsonl", "holdout3_blind.jsonl")]
ZONE = re.compile(r"^(PHỤ LỤC|Phụ lục|DANH MỤC|DANH SÁCH|\(Kèm theo|\(Ban hành kèm theo|\[\d+\])")
ATTACH = re.compile(r"\((Ban hành )?([Kk]èm theo|theo Quyết định)")  # attached Kế hoạch/Phụ lục header; holdout4 adds "(Ban hành theo Quyết định"
HEAD = re.compile(r"^Điều (\d+[a-zđ]?)\.")
DOCNUM = re.compile(r"\b\d+/(?:\d{4}/)?[A-ZĐ]{2,}")  # check 9: '12/2026/TT-BCT', '423/QĐ-TTg', '20/CĐ-TTg'
EXPECTED = {"single": 14, "paraphrase": 16, "multi_hop": 16, "multi_doc": 16, "table_appendix": 6, "validity_reasoning": 6, "unanswerable": 6}

def year(text):
    m = re.search(r"ngày \d+ tháng \d+ năm (\d{4})", text[:3000]); return m.group(1) if m else ""

def build(texts):
    with open(JSONL, "w", encoding="utf8") as f:
        for it in ITEMS:
            refs = [dict(doc_number=r[0], law_type=DOCS[r[0]][0],
                         year=DOCS[r[0]][2] if len(DOCS[r[0]]) > 2 else year(texts[DOCS[r[0]][1]]),
                         article=r[1], clause=r[2], point=r[3], **(r[4] if len(r) > 4 else {}))
                    for r in it["refs"]]
            rec = dict(id=it["id"], category=it["category"], question=it["question"], ground_truth=it["ground_truth"],
                       reference=it["excerpts"][0] if it["excerpts"] else it["ground_truth"],
                       expected_context_refs=refs, source_excerpt=" | ".join(it["excerpts"]),
                       source_file={d: DOCS[d][1] for d in dict.fromkeys(r[0] for r in it["refs"])})
            if it["category"] == "unanswerable":
                rec["unanswerable"] = True; rec["verify_keywords"] = dict(absent=it["absent"], near=it["near"])
            if it.get("synonym_pairs"): rec["synonym_pairs"] = it["synonym_pairs"]
            if it.get("note"): rec["note"] = it["note"]
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

CL = re.compile(r"^(\d+)\.(?:\[\d+\])?\s"); PT = re.compile(r"^([a-zđ])\)(?:\[\d+\])?\s")  # VBHN puts footnote marks "4.[11] ..."

def art_of(text, seg):
    """-> (article, zone, clause, point) for the first occurrence of seg in text (lines already normalised)."""
    lines = text.split("\n"); flat = "\n".join(lines); i = flat.find(seg)
    if i < 0:  # segment spans lines? compare with newlines folded to spaces
        i = flat.replace("\n", " ").find(seg)
    ln = flat[:i].count("\n")
    art, zone, cl, pt = "", False, "", ""
    for j in range(ln, -1, -1):
        m = HEAD.match(lines[j])
        if m: art = m.group(1); break
        if ZONE.match(lines[j]) or ATTACH.search(lines[j]): zone = True
        if not cl:
            mc = CL.match(lines[j]); mp = PT.match(lines[j])
            if mc: cl = mc.group(1)
            elif mp and not pt: pt = mp.group(1)
    return art, zone, cl, (pt if cl else "")

def num(a):
    m = re.search(r"(\d+[a-zđ]?)", a or ""); return m.group(1) if m else ""

def main():
    texts = {os.path.basename(p): extract(os.path.join(RAW, p)) for p in os.listdir(RAW) if p.endswith(".docx")}
    if "--build" in sys.argv: build(texts)
    items = [json.loads(l) for l in open(JSONL, encoding="utf8") if l.strip()]
    flat = {k: v.replace("\n", " ") for k, v in texts.items()}
    rep, bad, evid = [], 0, []; nseg = nok = nart = nart_ok = nzone = nreuse = 0
    old = [json.loads(l) for f in OLD for l in open(f, encoding="utf8") if l.strip()]
    old_q = {norm(o["question"]) for o in old}
    # old segment -> docs of the old item; reuse only counts within the same document (boilerplate such as
    # "Quyết định này có hiệu lực thi hành kể từ ngày ký ban hành." recurs across unrelated documents)
    old_seg = {}
    for o in old:
        docs = {norm_doc(r.get("doc_number", "")) for r in o.get("expected_context_refs", [])}
        for x in o.get("source_excerpt", "").split(" | "):
            if x.strip(): old_seg.setdefault(norm(x), set()).update(docs)
    old_refs = {(norm_doc(r.get("doc_number", "")), num(r.get("article", "")), num(r.get("clause", "")))
                for o in old for r in o.get("expected_context_refs", []) if num(r.get("article", ""))}
    for it in items:
        fails = []; lines = [f"[{it['id']}] {it['category']}"]
        if norm(it["question"]) in old_q: fails.append("question reused from old benchmarks")
        if not it["id"].startswith("h4_"): fails.append("id prefix")
        if DOCNUM.search(it["question"]): fails.append(f"question cites a document number: {DOCNUM.search(it['question']).group(0)}")
        for q, d in it.get("synonym_pairs", []):
            if norm(q).lower() not in norm(it["question"]).lower(): fails.append(f"synonym question term not in question: {q}")
            if not any(norm(d).lower() in flat[f].lower() for f in it["source_file"].values()): fails.append(f"synonym doc term not in source: {d}")
            lines.append(f"   synonym '{q}' -> '{d}'")
        if it.get("unanswerable"):
            if it["expected_context_refs"]: fails.append("unanswerable but has refs")
            kw = it["verify_keywords"]
            for k in kw["absent"]:
                hits = [f for f, t in flat.items() if norm(k).lower() in t.lower()]
                lines.append(f"   absent  '{k}': {len(hits)} files {hits}")
                if hits: fails.append(f"absent keyword found: {k}")
            for k in kw["near"]:
                hits = [f for f, t in flat.items() if norm(k).lower() in t.lower()]
                lines.append(f"   near    '{k}': {len(hits)} files {hits[:6]}")
        else:
            files = it["source_file"]; used = set()
            gold = {}
            for r in it["expected_context_refs"]: gold.setdefault(r["doc_number"], set()).add(num(r["article"]))
            gcl = {}  # (doc, art) -> {clause: {points}}
            for r in it["expected_context_refs"]:
                gcl.setdefault((r["doc_number"], num(r["article"])), {}).setdefault(num(r["clause"]), set()).add(re.sub(r"^Điểm\s*", "", (r["point"] or "").strip()))  # num() drops letter points
                k = (norm_doc(r["doc_number"]), num(r["article"]), num(r["clause"]))
                if k[1] and not (set(r) & {"appendix", "section"}) and (k in old_refs or (not k[2] and any(o[:2] == k[:2] for o in old_refs))):
                    fails.append(f"gold ref overlaps old benchmark: {r['doc_number']} Điều {k[1]} Khoản {k[2] or '-'}")
            seen_cl = set()
            for seg in it["source_excerpt"].split(" | "):
                s = norm(seg); nseg += 1
                hit = next((d for d, f in files.items() if s in flat[f]), None)
                # reuse = same document and identical segment, or containment either way for segments >= 25 chars
                same = {o for o, ds in old_seg.items() if hit and norm_doc(hit) in ds}
                if s in same or (len(s) >= 25 and any(s in o or (len(o) >= 25 and o in s) for o in same)):
                    nreuse += 1; fails.append(f"segment reused from old benchmarks: {seg[:60]}")
                if not hit: fails.append(f"segment not found: {seg[:80]}"); lines.append(f"   MISS  {seg[:90]}"); continue
                nok += 1; used.add(hit)
                art, zone, cl, pt = art_of(texts[files[hit]], s); nart += 1
                if zone: verdict = "zone(appendix/attached/footnote) - skipped"; nart_ok += 1; nzone += 1
                elif art in gold[hit] or (art == "" and gold[hit] == {""}): verdict = "OK"; nart_ok += 1
                else: verdict = f"ARTICLE MISMATCH (found Điều {art or '-'}, gold {sorted(gold[hit])})"; fails.append(verdict)
                if not zone and art and (hit, art) in gcl:
                    g = gcl[(hit, art)]; seen_cl.add((hit, art, cl))
                    if cl and cl not in g and "" not in g: fails.append(f"CLAUSE MISMATCH Điều {art}: found Khoản {cl}, gold {sorted(g)}"); verdict += " / KHOẢN?"
                    elif cl in g and pt and (g[cl] - {""}) and pt not in g[cl]: fails.append(f"POINT MISMATCH Điều {art} Khoản {cl}: found {pt}, gold {sorted(g[cl])}"); verdict += " / ĐIỂM?"
                lines.append(f"   found {hit:20s} Điều {art or '-':4s} K{cl or '-':3s} đ{pt or '-'} {verdict} | {seg[:60]}")
                evid.append(dict(id=it["id"], doc_number=hit, file=files[hit], article_found=art, clause_found=cl, point_found=pt, zone=zone, segment=seg))
            for d in files:
                if d not in used: fails.append(f"no segment from {d}")
            for r in it["expected_context_refs"]:  # every named Khoản evidenced (skip refs whose segments are all zone)
                k = (r["doc_number"], num(r["article"]), num(r["clause"]))
                if k[2] and any(e["doc_number"] == k[0] and e["article_found"] == k[1] and not e["zone"] for e in evid if e["id"] == it["id"]) and k not in seen_cl:
                    fails.append(f"no segment evidences {k[0]} Điều {k[1]} Khoản {k[2]}")
        bad += bool(fails)
        lines.insert(1, "   RESULT: " + ("PASS" if not fails else "FAIL: " + "; ".join(fails)))
        rep += lines
    cats = {c: sum(i["category"] == c for i in items) for c in EXPECTED}
    per_doc = {}
    for i in items:
        for d in i["source_file"]: per_doc[d] = per_doc.get(d, 0) + 1
    over = {d: n for d, n in per_doc.items() if n > 4}
    n_syn = sum(1 for i in items if i["category"] == "paraphrase" and i.get("synonym_pairs"))
    glob_fail = []
    if cats != EXPECTED: glob_fail.append(f"category counts {cats} != {EXPECTED}")
    if len(items) != 80: glob_fail.append(f"{len(items)} items != 80")
    if over: glob_fail.append(f"documents used by > 4 items: {over}")
    if n_syn < 10: glob_fail.append(f"only {n_syn} paraphrase items with synonym_pairs")
    if len({i['id'] for i in items}) != len(items): glob_fail.append("duplicate ids")
    head = [f"verify_holdout4: {len(items)} items, {len(items) - bad} pass, {bad} fail",
            f"global checks: {'PASS' if not glob_fail else 'FAIL: ' + '; '.join(glob_fail)}",
            f"documents covered: {len(per_doc)}; max items per document: {max(per_doc.values())}; paraphrase items with synonym_pairs: {n_syn}",
            f"excerpt segments found: {nok}/{nseg}; article check ok/zone-skipped: {nart_ok}/{nart} ({nzone} zone-skipped)",
            f"reuse vs old benchmarks (same doc): {nreuse} segments reused; questions checked against {len(old_q)} old questions",
            "categories: " + json.dumps({c: sum(i['category'] == c for i in items) for c in dict.fromkeys(i['category'] for i in items)}, ensure_ascii=False), ""]
    open(REPORT, "w", encoding="utf8").write("\n".join(head + rep) + "\n")
    with open(EVID, "w", encoding="utf8") as f:
        f.writelines(json.dumps(e, ensure_ascii=False) + "\n" for e in evid)
    print("\n".join(head)); sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
