"""Chép nguyên văn từ experiments/H (exp1_bm25.parse_doc, h_core.make_slices, các regex của g_pipeline và exp9_context)."""
import re, unicodedata
import tree as T

# chunk
CYR = str.maketrans("САВЕНКМОРТХсаеорх", "CABEHKMOPTXcaeopx")
def norm_num(s):
    s = unicodedata.normalize("NFC", s).translate(CYR).upper().replace("Đ", "D")
    return re.sub(r"\s+", "", s)
NUM_RE = re.compile(r"(\d+)\s*/\s*(?:(\d{4})\s*/\s*)?([A-ZĐa-zđСТ]+(?:\s*-\s*[A-ZĐa-zđ0-9СТ]+)+)")
DIEU_RE = re.compile(r"^Điều\s+(\d+[a-zđ]?)\.?\s*(.*)")
ROMAN_RE = re.compile(r"^([IVX]+)\.\s+(.*)")
KHOAN_RE = re.compile(r"^\d+\.\s")
def parse_doc(fname, text):
    lines = text.split("\n")
    so_hieu, loai, trich = "", "", []
    for i, l in enumerate(lines[:40]):
        if not so_hieu and l.startswith("Số:"):
            so_hieu = l[3:].strip()
        if so_hieu and not loai and re.match(r"^[A-ZĐÂÊÔƠƯĂÁÀẢÃẠẤẦẨẪẬẮẰẲẴẶÉÈẺẼẸẾỀỂỄỆÍÌỈĨỊÓÒỎÕỌỐỒỔỖỘỚỜỞỠỢÚÙỦŨỤỨỪỬỮỰÝỲỶỸỴ ]{3,}$", l) and "CỘNG HÒA" not in l:
            loai = l
            for l2 in lines[i + 1:i + 4]:
                if l2.isupper() and len(l2) > 5: trich.append(l2)
                else: break
            break
    head = f"{so_hieu} {loai} {' '.join(trich)}".strip()
    # segments: boundaries at Điều N. / Roman headings
    segs, cur, label, title = [], [], None, "Mở đầu"
    def flush():
        if cur: segs.append((label, title, cur[:]))
    for l in lines:
        m, r = DIEU_RE.match(l), ROMAN_RE.match(l)
        if m or r:
            flush(); cur.clear()
            label = f"Điều {m.group(1)}" if m else None
            title = l[:200]
        if l.startswith("Nơi nhận"):
            continue
        cur.append(l)
    flush()
    chunks = []
    for label, title, body in segs:
        # split long segment at Khoản boundaries into ~1500-char windows, keep Điều title as prefix
        win, size = [], 0
        for l in body:
            if size > 1500 and KHOAN_RE.match(l):
                chunks.append((label, title, "\n".join(win))); win, size = [], 0
            win.append(l); size += len(l)
        if win: chunks.append((label, title, "\n".join(win)))
    return {"file": fname, "so_hieu": so_hieu, "key": norm_num(so_hieu), "head": head,
            "chunks": [{"dieu": lab, "text": f"{head} | {ttl}\n{txt}"} for lab, ttl, txt in chunks]}

# từ khóa: âm tiết + cặp âm tiết (exp1_bm25.toks); truy vấn FTS5 phải tách đúng như vậy
def toks(s):
    w = re.findall(r"\w+", unicodedata.normalize("NFC", s).lower())
    return w + [a + "_" + b for a, b in zip(w, w[1:])]

# slice
KHOAN = re.compile(r"^(\d+)\.\s")
def make_slices(n):
    """slice = one Khoản-ish block (<=1200 chars) or one table row (+ table header). First line of node = title."""
    out, cur = [], []
    def flush():
        if cur: out.append("\n".join(cur))
    for l in n["lines"][1:] or n["lines"]:
        if l.startswith("‖"):
            flush(); cur = []
            row = next((r for r in n["rows"] if r["text"] == l), None)
            hdr = row["header"] if row and row["header"] and row["header"] != l else ""
            out.append((hdr + "\n" if hdr else "") + l); continue
        if cur and (KHOAN.match(l) or sum(map(len, cur)) > 1200):
            flush(); cur = []
        cur.append(l)
    flush()
    return out

# tính sẵn cho truy vấn
EFFECT = re.compile(r"hiệu lực|thi hành", re.I)
ISSUE = re.compile(r"kèm theo|Phụ lục|Danh mục|ban hành|Công bố|phê duyệt", re.I)
AMENDING = re.compile(r"sửa đổi|bổ sung|bãi bỏ|thay thế", re.I)
OPS = re.compile(r"^(\d+\.\s*|[a-zđ]\)\s*)?(Sửa đổi|Bổ sung|Thay thế|Bãi bỏ|Thay cụm từ|Điều chỉnh)")
PROVINCES = ["Hà Nội", "Hồ Chí Minh", "TP.HCM", "TP HCM", "Hải Phòng", "Đà Nẵng", "Huế", "Cần Thơ", "Lai Châu", "Điện Biên",
             "Sơn La", "Lạng Sơn", "Quảng Ninh", "Thanh Hóa", "Nghệ An", "Hà Tĩnh", "Cao Bằng", "Tuyên Quang", "Lào Cai",
             "Thái Nguyên", "Phú Thọ", "Bắc Ninh", "Hưng Yên", "Ninh Bình", "Quảng Trị", "Quảng Ngãi", "Gia Lai",
             "Khánh Hòa", "Lâm Đồng", "Đắk Lắk", "Đồng Nai", "Tây Ninh", "Vĩnh Long", "Đồng Tháp", "Cà Mau", "An Giang"]
OLD_TO_NEW = {"TP.HCM": "Hồ Chí Minh", "TP HCM": "Hồ Chí Minh", "Quảng Bình": "Quảng Trị", "Ninh Thuận": "Khánh Hòa", "Thừa Thiên Huế": "Huế", "Bình Định": "Gia Lai",
              "Kon Tum": "Quảng Ngãi", "Đắk Nông": "Lâm Đồng", "Bình Thuận": "Lâm Đồng", "Phú Yên": "Đắk Lắk",
              "Hà Nam": "Ninh Bình", "Nam Định": "Ninh Bình", "Thái Bình": "Hưng Yên", "Hải Dương": "Hải Phòng",
              "Bắc Giang": "Bắc Ninh", "Vĩnh Phúc": "Phú Thọ", "Hòa Bình": "Phú Thọ", "Yên Bái": "Lào Cai",
              "Hà Giang": "Tuyên Quang", "Bắc Kạn": "Thái Nguyên", "Quảng Nam": "Đà Nẵng", "Bình Dương": "Hồ Chí Minh",
              "Bà Rịa - Vũng Tàu": "Hồ Chí Minh", "Long An": "Tây Ninh", "Tiền Giang": "Đồng Tháp", "Bến Tre": "Vĩnh Long",
              "Trà Vinh": "Vĩnh Long", "Sóc Trăng": "Cần Thơ", "Hậu Giang": "Cần Thơ", "Bạc Liêu": "Cà Mau",
              "Kiên Giang": "An Giang", "Bình Phước": "Đồng Nai"}
def fold(s):  # accent-insensitive compare
    import unicodedata
    s = unicodedata.normalize("NFD", T.norm(s).lower().replace("đ", "d"))
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
XREF = re.compile(r"\bĐiều\s+(\d+[a-zđ]?)\b(?!\s*(?:của\s+)?(?:Luật|Nghị định|Thông tư|Quyết định|Nghị quyết|Bộ luật))")
