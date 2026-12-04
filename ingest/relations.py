"""M5: quan hệ bãi bỏ / thay thế / chú thích sửa đổi -> bảng relations (D1).

Luật R2, R3, R5 chép từ experiments/F/exp_f4_relations.py (strict). Khác bản nghiên cứu ở một điểm: số hiệu GIỮ NĂM
(bỏ năm thì 76/2007/NĐ-CP khớp nhầm với 76/2026/NĐ-CP). R1, R4 không dùng vì giao diện không hiện.
Tính lại toàn bộ mỗi lần chạy. Chạy từ thư mục gốc:  python ingest/relations.py
Sinh ingest/out/relations.sql và nạp luôn vào ingest/out/legalrag.sqlite.
"""
import glob, json, os, re, sqlite3, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import chunking as C, tree as T

REF = re.compile(r"\d+\s*/\s*(?:\d{4}\s*/\s*)?(?:QH\d+|[A-ZĐa-zđСТ]+(?:\s*-\s*[A-ZĐa-zđ0-9СТ]+)+)")
EFFECT = re.compile(r"hiệu lực|thi hành|chuyển tiếp|bãi bỏ|thay thế", re.I)
PARTIAL = re.compile(r"\b(Điều|điều|khoản|Khoản|điểm|Điểm|Chương|chương|Mục|mục|Mẫu|mẫu|Phụ lục|phụ lục|thủ tục|số thứ tự|STT|phần|Phần|danh mục|Danh mục)\b")
SRC_MAX = 600

def refs(s, self_key):  # [(khoá chuẩn, chữ như trong văn bản)]
    return [(C.norm_num(m.group(0)), re.sub(r"\s+", "", m.group(0))) for m in REF.finditer(s)
            if C.norm_num(m.group(0)) != self_key and not re.search(r"\d\.$", s[:m.start()])]  # bỏ số bị cắt, ví dụ 66.7/2025

def extract(d):
    so = C.norm_num(d["so_hieu"]); out = []
    ty = " ".join(l for l in d["nodes"][0]["lines"][:15] if l.isupper() and len(l) > 8)
    def add(rule, typ, ref, src, node=""):
        m = REF.search(src)
        pre = src[:m.start()] if m else src  # nêu Điều/khoản/phụ lục... trước số hiệu thì chỉ tác động một phần
        scope = "partial" if PARTIAL.search(pre) or rule == "R5" else "whole"
        out.append({"subj": so, "type": typ, "obj": ref[0], "obj_label": ref[1], "node": node or "", "scope": scope, "rule": rule,
                    "src": src if len(src) <= SRC_MAX else src[:SRC_MAX].rsplit(" ", 1)[0] + " …"})
    main = [n for n in d["nodes"] if n["kind"] == "dieu" and n["sub"] is None]
    subs = {}
    for n in d["nodes"]:
        if n["kind"] == "dieu" and n["sub"]: subs.setdefault(n["sub"], []).append(n)
    # R2: Điều cuối / Điều hiệu lực
    finals = [n for grp in [main] + list(subs.values()) for n in grp
              if EFFECT.search(n["lines"][0]) or n is grp[-1] or (len(grp) > 1 and n is grp[-2])]
    for n in finals:
        pending, item_rx = None, None
        for l in n["lines"]:
            if pending and item_rx.match(l):  # mục liệt kê dưới "... bãi bỏ/thay thế ... sau:"
                rs = refs(l, so)
                if rs: add("R2", pending, rs[0], l, n["article"])
                continue
            pending = None
            if l.rstrip().endswith(":") and "cụm từ" not in l:
                pending = "replaces" if re.search(r"thay thế", l, re.I) else ("repeals" if re.search(r"bãi bỏ|hết hiệu lực", l, re.I) else None)
                item_rx = re.compile(r"^([a-zđ]\)|-|\+)\s*") if re.match(r"^\d+\.", l) else re.compile(r"^(\d+\.|[a-zđ]\)|-|\+)\s*")
            for sent in re.split(r"(?<=[.;])\s+", l):
                if "cụm từ" in sent or sent.startswith("Căn cứ") or re.search(r"được (sửa đổi|thay thế|bãi bỏ)[^.;]*bởi", sent): continue
                if re.search(r"thủ tục hành chính", sent) and re.search(r"[Cc]ông bố", sent): continue
                if re.search(r"đã được sửa đổi|[Ss]ửa đổi, bổ sung, bãi bỏ", sent): continue
                t = "replaces" if re.search(r"thay thế", sent, re.I) else ("repeals" if re.search(r"bãi bỏ|hết hiệu lực", sent, re.I) else None)
                if t:
                    for r in refs(sent, so): add("R2", t, r, sent, n["article"])
    # R3: trích yếu "BÃI BỎ ..."
    if re.search(r"\bBÃI BỎ\b", ty):
        for n in main[:2]:
            for l in n["lines"][1:]:
                if re.match(r"^(\d+\.|[a-zđ]\)|-)\s*", l):
                    rs = refs(l, so)
                    if rs: add("R3", "repeals", rs[0], l, n["article"])
    # R5: chú thích của văn bản hợp nhất
    if d["is_vbhn"]:
        for n in d["nodes"]:
            if n["kind"] == "footnote" and re.search(r"được (sửa đổi|bổ sung|bãi bỏ|thay thế)[^.]*theo quy định tại", n["text"]):
                typ = "repealed_by" if "bãi bỏ" in n["text"][:120] else "amended_by"
                for r in refs(n["text"], so)[:1]: add("R5", typ, r, n["text"], n["article"])
    seen, ded = set(), []
    for e in out:
        k = (e["type"], e["obj"], e["scope"], e["node"] if e["rule"] == "R5" else "")
        if k not in seen: seen.add(k); ded.append(e)
    return ded

COLS = ("subj", "type", "obj", "obj_label", "node", "scope", "rule", "src")

def build(raw, out):
    edges = [e for f in sorted(glob.glob(os.path.join(raw, "*.docx"))) for e in extract(T.parse(f))]
    lit = lambda v: "'" + str(v).replace("\x00", "").replace("'", "''") + "'"
    sql = ["DROP TABLE IF EXISTS relations",
           f"CREATE TABLE relations({', '.join(c + ' TEXT' for c in COLS)})",
           "CREATE INDEX relations_obj ON relations(obj)",
           "CREATE INDEX relations_subj ON relations(subj, node)"]
    sql += [f"INSERT INTO relations({','.join(COLS)}) VALUES({','.join(lit(e[c]) for c in COLS)})" for e in edges]
    with open(os.path.join(out, "relations.sql"), "w", encoding="utf-8", newline="\n") as f: f.write(";\n".join(sql) + ";\n")
    db = sqlite3.connect(os.path.join(out, "legalrag.sqlite"))
    for s in sql: db.execute(s)
    db.commit(); db.close()
    return edges

if __name__ == "__main__":
    edges = build(os.path.join(ROOT, "data", "raw"), os.path.join(HERE, "out"))
    count = {}
    for e in edges:
        k = f"{e['rule']} {e['type']} {e['scope']}"; count[k] = count.get(k, 0) + 1
    print(json.dumps({"edges": len(edges), "by": dict(sorted(count.items()))}, ensure_ascii=False, indent=1))
