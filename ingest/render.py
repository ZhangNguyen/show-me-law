"""Dựng bản hiển thị "giống file Word" cho từng văn bản: worker/public/vanban/<tên file>.htm
LibreOffice đổi .docx sang HTML (giữ bảng, căn lề, đậm/nghiêng), sau đó chỉ giữ lại thẻ và thuộc tính an toàn.
Cần: soffice, lxml. Chạy từ thư mục gốc:  python ingest/render.py     (--check chỉ so chữ với .docx)
"""
import glob, io, os, re, subprocess, sys, tempfile, unicodedata, zipfile
from lxml import etree, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW, OUT = os.path.join(ROOT, "data", "raw"), os.path.join(ROOT, "worker", "public", "vanban")
TAGS = {"p", "div", "table", "colgroup", "col", "tbody", "thead", "tr", "td", "th", "br", "b", "i", "u", "sup", "sub", "span", "font", "ol", "ul", "li",
        "h1", "h2", "h3", "h4", "h5", "h6", "img", "a"}
ATTRS = {"style", "align", "valign", "width", "height", "colspan", "rowspan", "size", "color", "face", "cellpadding", "cellspacing", "bgcolor", "border"}

def clean(body):
    for e in list(body.iter()):
        if e is body: continue
        if not isinstance(e.tag, str) or e.tag in ("script", "style", "iframe", "object", "embed", "form", "link", "meta"):
            e.drop_tree(); continue
        if e.tag not in TAGS: e.drop_tag(); continue
        if e.tag == "img" and not e.get("src", "").startswith("data:image/"): e.drop_tree(); continue
        for a, v in list(e.attrib.items()):
            if e.tag == "img" and a == "src": continue
            if a not in ATTRS or (a == "style" and re.search(r"url\(|expression|@import|position", v, re.I)): del e.attrib[a]
        if e.tag == "a": e.tag = "span"  # bỏ liên kết và mốc nội bộ
    return "".join([body.text or ""] + [etree.tostring(c, encoding="unicode", method="html") for c in body])

def squash(s):  # so chữ: bỏ mọi khoảng trắng
    return re.sub(r"\s+", "", unicodedata.normalize("NFC", s))

def docx_text(path):
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    z = zipfile.ZipFile(path)
    return squash("".join(t.text or "" for t in etree.fromstring(z.read("word/document.xml")).iter(ns + "t")))

def check():
    bad = []
    for f in sorted(glob.glob(os.path.join(RAW, "*.docx"))):
        stem = os.path.splitext(os.path.basename(f))[0]
        got = squash(html.fromstring(f"<div>{io.open(os.path.join(OUT, stem + '.htm'), encoding='utf-8').read()}</div>").text_content())
        want = docx_text(f)
        if got != want:
            i = next((i for i, (a, b) in enumerate(zip(got, want)) if a != b), min(len(got), len(want)))
            bad.append((stem, len(want), len(got), want[i:i + 50], got[i:i + 50]))
    print(f"so chữ với .docx: {len(glob.glob(os.path.join(RAW, '*.docx'))) - len(bad)} văn bản khớp, {len(bad)} lệch")
    for b in bad[:8]: print("   ", b)

def main():
    os.makedirs(OUT, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        files = sorted(glob.glob(os.path.join(RAW, "*.docx")))
        subprocess.run(["soffice", "--headless", "--convert-to", "html:HTML (StarWriter):EmbedImages", "--outdir", tmp, *files],
                       check=True, stdout=subprocess.DEVNULL, env={**os.environ, "HOME": tmp})
        for f in files:
            stem = os.path.splitext(os.path.basename(f))[0]
            body = html.parse(os.path.join(tmp, stem + ".html"), html.HTMLParser(encoding="utf-8")).getroot().find("body")
            io.open(os.path.join(OUT, stem + ".htm"), "w", encoding="utf-8", newline="\n").write(clean(body))
    print("đã dựng", len(files), "văn bản vào", os.path.relpath(OUT, ROOT))

if __name__ == "__main__":
    if "--check" not in sys.argv: main()
    check()
