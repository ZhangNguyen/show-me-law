"""Chép từ scripts/eval/extract.py: docx -> mỗi đoạn một dòng."""
import zipfile, re, glob, os, unicodedata, html
def norm(s): return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s.replace("\xa0", " "))).strip()
def extract(path):
    x = zipfile.ZipFile(path).read("word/document.xml").decode("utf8")
    out = []
    for p in re.findall(r"<w:p[ >].*?</w:p>", x, flags=re.S):
        p = re.sub(r"<w:tab/>", " ", p)
        t = "".join(re.findall(r"<w:t[^>]*>(.*?)</w:t>", p, flags=re.S))
        out.append(norm(html.unescape(t)))
    return "\n".join(l for l in out if l)
