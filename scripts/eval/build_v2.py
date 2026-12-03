"""Build data/eval/legal_benchmark_v2.jsonl from items_v2.py and verify source_excerpt against data/raw.
Verification: every segment of source_excerpt (split on ' | ') must occur, after NFC + NBSP/whitespace normalisation,
in the text of one of the item's source files; every file listed for an item must contribute >=1 segment.
Run: python build_v2.py [--force]  -> writes jsonl (only if all verified, or --force) + data/eval/verify_report_v2.txt
"""
import json, re, sys, os, glob
sys.path.insert(0, os.path.dirname(__file__))
from extract import extract, norm
from items_v2 import ITEMS, N
RAW = r"C:\AI\LegalRAG\data\raw"; OUT = r"C:\AI\LegalRAG\data\eval"
PREFIX = {  # doc_number -> file name prefix in data/raw
 "28/VBHN-VPQH": "28_VBHN", "29/VBHN-VPQH": "29_VBHN", "33/VBHN-VPQH": "33_VBHN", "48/VBHN-VPQH": "48_VBHN", "49/VBHN-VPQH": "49_VBHN",
 "39/2026/QĐ-UBND": "39_2026_QD-UBND", "427/QĐ-TTg": "427_QD-TTg", "426/QĐ-TTg": "426_QD-TTg", "972/QĐ-UBND": "972_QD-UBND",
 "1314/QĐ-UBND": "1314_QD-UBND", "423/QĐ-BVHTTDL": "423_QD-BVHTTDL", "13/VBHN-BXD": "13_VBHN-BXD", "12/VBHN-BXD": "12_VBHN-BXD",
 "11/VBHN-BXD": "11_VBHN-BXD", "10/VBHN-BXD": "10_VBHN-BXD", "10/VBHN-BYT": "10_VBHN-BYT", "76/2026/NĐ-CP": "76_2026_ND-CP",
 "71/2026/NĐ-CP": "71_2026_ND-CP", "75/2026/NĐ-CP": "75_2026_ND-CP", "74/2026/NĐ-CP": "74_2026_ND-CP", "69/2026/NĐ-CP": "69_2026_ND-CP",
 "72/2026/NĐ-CP": "72_2026_ND-CP", "46/NQ-CP": "46_NQ-CP", "47/NQ-CP": "47_NQ-CP", "17/2026/TT-BQP": "17_2026_TT-BQP",
 "26/2026/QĐ-UBND": "26_2026_QD-UBND", "20/2026/TT-BTC": "20_2026_TT-BTC", "22/CĐ-TTg": "22_CD-TTg", "779/QĐ-UBND": "779_QD-UBND",
 "16/2026/TT-BTC": "16_2026_TT-BTC", "19/2026/TT-BTC": "19_2026_TT-BTC", "1767/QĐ-BKHCN": "1767_QD-BKHCN", "12/2026/TT-BCT": "12_2026_TT-BCT",
}
def fname(p):
    m = glob.glob(RAW + "\\" + p + "*.docx"); assert len(m) == 1, (p, m); return os.path.basename(m[0])
FILES = {d: fname(p) for d, p in PREFIX.items()}
LT = [("VBHN", "Văn Bản Hợp Nhất"), ("NQ-", "Nghị Quyết"), ("NĐ-", "Nghị Định"), ("QĐ-", "Quyết Định"), ("TT-", "Thông Tư"), ("CĐ-", "Công Điện")]
def ltype(d):
    s = d.split("/")[-1]
    return next((v for k, v in LT if s.startswith(k)), "")
def year(d):
    m = re.search(r"/(20\d\d)/", d)
    if m: return m.group(1)
    head = "\n".join(extract(RAW + "\\" + FILES[d]).split("\n")[:6])
    m = re.search(r"ngày \d+ tháng \d+ năm (\d{4})", head)
    return m.group(1) if m else ""
def ref(t):
    d, a, c, p = t
    return dict(doc_number=d, law_type=ltype(d), year=year(d), article=a, clause=c, point=p)

def build():
    rows, cnt = [], {}
    for it in ITEMS:
        c = it["category"]; cnt[c] = cnt.get(c, 0) + 1
        refs = [ref(t) for t in it["refs"]]
        docs = list(dict.fromkeys(r["doc_number"] for r in refs))
        row = dict(id=("nodoc_%03d" if c == N else "valid_%03d") % cnt[c], category=c, question=it["question"],
                   ground_truth=it["ground_truth"], reference=it["reference"], expected_context_refs=refs,
                   source_excerpt=it["source_excerpt"], source_file={d: FILES[d] for d in docs})
        if it["note"]: row["note"] = it["note"]
        rows.append(row)
    return rows

def verify(rows):
    cache, ok, tot, fails = {}, 0, 0, []
    for r in rows:
        segs = [s.strip() for s in r["source_excerpt"].split(" | ")]
        used = set()
        for s in segs:
            tot += 1; hit = False
            for d, f in r["source_file"].items():
                if f not in cache: cache[f] = norm(extract(RAW + "\\" + f))
                if norm(s) in cache[f]: hit = True; used.add(d)
            ok += hit
            if not hit: fails.append((r["id"], s[:120]))
        for d in r["source_file"]:
            if d not in used: fails.append((r["id"], "doc without verified segment: " + d))
    return ok, tot, fails

if __name__ == "__main__":
    rows = build(); ok, tot, fails = verify(rows)
    cats = {}
    for r in rows: cats[r["category"]] = cats.get(r["category"], 0) + 1
    bad = {i for i, _ in fails}
    rep = [f"items={len(rows)} per_category={cats}", f"excerpt segments verified: {ok}/{tot} ({ok/tot:.1%})",
           f"items fully verified: {len(rows) - len(bad)}/{len(rows)}"] + [f"FAIL {i}: {s}" for i, s in fails]
    print("\n".join(rep))
    open(OUT + r"\verify_report_v2.txt", "w", encoding="utf8").write("\n".join(rep) + "\n")
    if not fails or "--force" in sys.argv:
        with open(OUT + r"\legal_benchmark_v2.jsonl", "w", encoding="utf8") as f:
            for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
