r"""Agent F: deterministic docx -> node tree (main body / attached sub-document / appendix / table row / VBHN footnote).
No deps beyond stdlib. Each node carries a citation in the gold convention:
  Điều node            -> {doc, article: "Điều N"}  (sub-document Điều keep their own number, like the gold set)
  appendix/row/section -> {doc, article: <Điều of the main decision that issues the attachment>, path: "Phụ lục I › STT 4"}
  prose in doc w/o Điều-> {doc, article: "", path: "II › 2"}
Run self-check:  python C:\AI\LegalRAG\experiments\F\tree.py
"""
import re, zipfile, html, unicodedata, os, glob
import xml.etree.ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
CYR = str.maketrans("САВЕНКМОРТХсаеорхукв", "CABEHKMOPTXcaeopxykb")
def norm(s): return re.sub(r"\s+", " ", unicodedata.normalize("NFC", (s or "").replace("\xa0", " "))).strip()
def lab(s): return unicodedata.normalize("NFKC", s).translate(CYR)  # label matching only; text keeps original chars

def read_docx(path):
    """Ordered lines; table rows become one line '‖ c1 | c2 | ...' (merged cells de-duplicated) + is_row flag."""
    root = ET.fromstring(zipfile.ZipFile(path).read("word/document.xml"))
    out = []
    def ptext(p):
        return norm("".join((t.text or "") if t.tag == W + "t" else " " for t in p.iter() if t.tag in (W + "t", W + "tab")))
    for el in root.find(W + "body"):
        if el.tag == W + "p":
            t = ptext(el)
            if t: out.append((t, False))
        elif el.tag == W + "tbl":
            rows = list(el.iter(W + "tr"))
            if len(rows) <= 2 and max((len(list(r.iter(W + "tc"))) for r in rows), default=0) <= 2:
                for r in rows:  # layout table (agency | national motto, signature): keep as plain lines
                    for tc in r.iter(W + "tc"):
                        for p in tc.iter(W + "p"):
                            t = ptext(p)
                            if t: out.append((t, False))
                continue
            for r in rows:
                cells = []
                for tc in r.findall(W + "tc"):
                    c = " ".join(t for t in (ptext(p) for p in tc.iter(W + "p")) if t)
                    if not cells or c != cells[-1]: cells.append(c)  # merged cells repeat the label
                if any(cells): out.append(("‖ " + " | ".join(cells), True))
    return out

DIEU = re.compile(r"^Điều\s+(\d+[a-zđ]?)\s*\.")
PL = re.compile(r"^(PHỤ LỤC|Phụ lục|PHỤ LỤC)\b\s*([IVXLC]+|\d+|[A-Z])?", re.I)
ATTACH = re.compile(r"^(QUY ĐỊNH|QUY CHẾ|ĐỀ ÁN|CHIẾN LƯỢC|KẾ HOẠCH|DANH MỤC|CHƯƠNG TRÌNH|HƯỚNG DẪN|BỘ QUY TẮC|QUY TRÌNH|PHƯƠNG ÁN|ĐIỀU LỆ|BIỂU|MẪU)\b")
SEC = re.compile(r"^(?:(PHẦN|Phần)\s+([IVXLC]+|\d+)|([IVXLC]+)\.|([A-ZĐ])\.|(\d+(?:\.\d+)*)\.|(Mục)\s+(\d+))\s")
CHUONG = re.compile(r"^Chương\s+([IVXLC]+)\s*\.?\s*$|^Chương\s+([IVXLC]+)\b")
FOOT = re.compile(r"^\[(\d+)\]")
END_MAIN = re.compile(r"^(Nơi nhận|XÁC THỰC VĂN BẢN HỢP NHẤT|(TM|KT|Q|TL)\. [A-ZĐ]|PHỤ LỤC\b)")

def parse(path):
    lines = read_docx(path)
    so = next((l[3:].strip() for l, _ in lines[:40] if l.startswith("Số:")), os.path.basename(path))
    is_vbhn = "VBHN" in lab(so).upper()
    nodes, cur = [], None
    zone, sub, att_label, issue_dieu = "main", None, "", ""
    main_dieus, last_n, sec_path, chuong = [], 0, [], ""
    def new(kind, label, article, path):
        nonlocal cur
        cur = {"doc": so, "file": os.path.basename(path_), "sub": sub, "kind": kind, "label": label, "article": article,
               "path": path, "lines": [], "rows": []}
        nodes.append(cur)
    path_ = path
    new("preamble", "Phần đầu", "", "")
    seen_dieu = False
    for t, is_row in lines:
        L = lab(t)
        if zone == "main" and END_MAIN.match(L) and (seen_dieu or len(nodes) > 0):
            zone = "tail"
            if not L.startswith("PHỤ LỤC"):
                new("tail", "Nơi nhận/chữ ký", "", ""); cur["lines"].append(t); continue
        if is_vbhn and zone != "main" and FOOT.match(L):
            new("footnote", f"[{FOOT.match(L).group(1)}]", "", ""); cur["lines"].append(t); continue
        if not is_row:
            m_pl = PL.match(L) if zone != "main" else None
            if m_pl and len(t) < 160:
                zone, sub, sec_path = "attach", None, []
                att_label = "Phụ lục" + (f" {m_pl.group(2)}" if m_pl.group(2) else "")
                new("appendix", att_label, issue_dieu or "Điều 1", att_label); cur["lines"].append(t); continue
            if zone != "main" and ATTACH.match(L) and t.isupper() and len(t) < 200 and not (cur and cur["kind"] == "appendix" and not cur["lines"][1:]):
                zone, sub, sec_path, last_n = "attach", f"kem:{t[:40]}", [], 0
                att_label = t[:60]
                new("appendix", att_label, issue_dieu or "Điều 1", att_label); cur["lines"].append(t); continue
            m = DIEU.match(L)
            if m and not (cur and cur.get("quoted")):
                n = m.group(1); seen_dieu = True
                num = int(re.match(r"\d+", n).group())
                if zone == "main":
                    main_dieus.append(f"Điều {n}")
                    if not issue_dieu and re.search(r"(kèm theo|Phụ lục|Danh mục|ban hành|Công bố|phê duyệt)", t, re.I):
                        issue_dieu = f"Điều {n}"
                else:
                    if sub is None: sub = f"kem:{att_label}"
                    if num <= last_n and last_n: sub = sub + "+"
                last_n = num
                new("dieu", f"Điều {n}", f"Điều {n}", ("" if zone == "main" else att_label + " › ") + f"Điều {n}")
                cur["lines"].append(t); sec_path = []; continue
            mc = CHUONG.match(L)
            if mc: chuong = t; cur["lines"].append(t); continue
            ms = SEC.match(L + " ")
            if ms and cur["kind"] in ("appendix", "section", "preamble", "prose") and len(t) < 300 and zone != "main" or \
               (ms and zone == "main" and not seen_dieu and cur["kind"] in ("preamble", "prose") and (ms.group(3) or ms.group(1))):
                key = next(g for g in ms.groups() if g)
                if ms.group(1): key = f"Phần {ms.group(2)}"
                if ms.group(6): key = f"Mục {ms.group(7)}"
                lvl = 0 if (ms.group(1) or ms.group(3)) else (1 if ms.group(4) else 2)
                sec_path = [p for p in sec_path if p[0] < lvl] + [(lvl, key)]
                spath = " › ".join(k for _, k in sec_path)
                if zone == "main":  # doc without Điều (KH, TB, CĐ, HD): prose sections, doc-level citation
                    new("prose", spath, "", spath)
                else:
                    new("section", spath, cur["article"] if cur["kind"] != "preamble" else issue_dieu or "Điều 1",
                        att_label + " › " + spath)
                cur["lines"].append(t); continue
        if is_row and cur["kind"] in ("appendix", "section", "dieu", "prose", "preamble"):
            cells = t[2:].split(" | ")
            if not cur["rows"] and not re.match(r"^\d+[.]?$", cells[0]):
                cur["header"] = t  # first non-numbered row of a table = column header
            stt = cells[0] if re.match(r"^\d+(\.\d+)*[.]?$", cells[0]) else ""
            code = next((c for c in cells if re.match(r"^\d\.\d{6}$|^\d+\.\d{4}\.\d{4}$", c)), "")
            cur["rows"].append({"stt": stt.rstrip("."), "code": code, "text": t, "header": cur.get("header", "")})
        cur["lines"].append(t)
    owner = {}  # VBHN marker [n] -> Điều that carries it; the footnote cites that Điều (gold convention)
    for n in nodes:
        if n["kind"] == "dieu":
            for m in re.findall(r"\[(\d+)\]", "\n".join(n["lines"])): owner.setdefault(m, n)
    for n in nodes:
        if n["kind"] == "footnote" and n["label"][1:-1] in owner:
            o = owner[n["label"][1:-1]]; n["article"], n["path"] = o["article"], o["path"] + " › chú thích " + n["label"]
    for n in nodes:
        n["text"] = "\n".join(n["lines"])
    nodes += subsections(nodes)
    for n in nodes:
        n["cite"] = {"doc_number": n["doc"], "article": n["article"], "path": n["path"]}
    return {"so_hieu": so, "file": os.path.basename(path), "nodes": nodes, "issue_dieu": issue_dieu or "Điều 1",
            "main_dieus": main_dieus, "is_vbhn": is_vbhn}

LONG = 6000
def subsections(nodes):
    """Round 2: a long Điều (Chiến lược/Đề án written straight into Điều 1, long Điều with many Khoản) gets extra
    'subsec' nodes at 'I.'/'1.' headings so retrieval/zoom can reach deep parts. They duplicate text of their parent Điều
    (kind='subsec', parent=index) and must be skipped when a whole document is rendered."""
    out = []
    for pi, n in enumerate(nodes):
        if n["kind"] != "dieu" or len(n["text"]) <= LONG: continue
        openn = {}  # level 0 = I., 1 = 1., 2 = a) ; nested nodes overlap (a numbered node contains its points)
        for l in n["lines"][1:]:
            m = re.match(r"^([IVXL]+)\.\s|^(\d+)\.\s|^([a-zđ])\)\s", lab(l))
            if m:
                lvl = 0 if m.group(1) else (1 if m.group(2) else 2)
                openn = {k: v for k, v in openn.items() if k < lvl}
                if lvl == 0: key = m.group(1)
                elif lvl == 1: key = (openn[0]["label"] + " › " if 0 in openn else "Khoản ") + m.group(2)
                else: key = (openn[1]["label"] if 1 in openn else (openn[0]["label"] if 0 in openn else "")) + " › " + m.group(3) + ")"
                cur = {**{k: n[k] for k in ("doc", "file", "sub", "article")}, "kind": "subsec", "label": key.strip(" ›"),
                       "path": n["path"] + " › " + key.strip(" ›"), "lines": [], "rows": [], "parent": pi}
                openn[lvl] = cur; out.append(cur)
            for v in openn.values(): v["lines"].append(l)
    for s in out:
        s["text"] = "\n".join(s["lines"])
    return out

def flat(s):  # comparison form: drop table separators so excerpts taken from cell-per-line text still match
    return re.sub(r"\s+", " ", norm(s).replace("‖", " ").replace(" | ", " ")).strip()

if __name__ == "__main__":
    RAW = r"C:\AI\LegalRAG\data\raw"
    d = parse(os.path.join(RAW, "563_QD-BYT_696825.docx"))
    kinds = [n["kind"] for n in d["nodes"]]
    assert "appendix" in kinds and d["issue_dieu"] == "Điều 1", (kinds[:20], d["issue_dieu"])
    rows = [r for n in d["nodes"] for r in n["rows"]]
    assert any(r["stt"] == "4" for r in rows), "STT rows parsed"
    d = parse(os.path.join(RAW, "11_2026_QD-UBND_697188.docx"))
    subs = {n["sub"] for n in d["nodes"] if n["kind"] == "dieu"}
    assert len(subs) >= 2, subs  # QĐ Điều 1-3 + Quy định kèm theo
    print("self-check ok")
