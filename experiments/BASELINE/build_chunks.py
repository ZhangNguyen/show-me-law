"""B1: cửa sổ trượt theo ký tự (1000, gối 200; nếu có khoảng trắng trong 100 ký tự cuối thì cắt lùi về đó). Không tách theo Điều.
Nguồn: ingest/out/legalrag.sqlite (chỉ đọc). Văn bản đầy đủ = nối text của nodes theo ord (documents.full rỗng với văn bản >12k ký tự).
Trường 'dieu' trong chunks.jsonl CHỈ dùng cho biến thể B2; B1 không đọc nó. Chạy: python experiments/BASELINE/build_chunks.py"""
import json, re, sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SIZE, OVERLAP, BACK = 1000, 200, 100
HEAD = re.compile(r"(?m)^Điều\s+(\d+[a-zđ]?)\s*\.")


def window(text):
    n, s, out = len(text), 0, []
    while s < n:
        e = min(s + SIZE, n)
        if e < n:
            seg = text[max(s, e - BACK):e]
            p = max(seg.rfind(" "), seg.rfind("\n"))
            if p >= 0:
                e = max(s, e - BACK) + p + 1 if (max(s, e - BACK) + p + 1) > s + OVERLAP else e
        if text[s:e].strip():
            out.append((s, e))
        if e >= n:
            break
        s = max(e - OVERLAP, s + 1)
    return out


def main():
    db = sqlite3.connect("file:" + (ROOT / "ingest" / "out" / "legalrag.sqlite").as_posix() + "?mode=ro", uri=True)
    docs = db.execute("SELECT doc_id, so_hieu FROM documents ORDER BY doc_id").fetchall()
    total, nchar = 0, 0
    with open(HERE / "chunks.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for doc_id, so_hieu in docs:
            text = "\n".join(r[0] or "" for r in db.execute("SELECT text FROM nodes WHERE doc_id=? ORDER BY ord", (doc_id,)))
            nchar += len(text)
            heads = [(m.start(), "Điều " + m.group(1)) for m in HEAD.finditer(text)]
            for (s, e) in window(text):
                dieu = ""
                for pos, lab in heads:
                    if pos <= s:
                        dieu = lab
                    else:
                        break
                f.write(json.dumps({"id": total, "doc_id": doc_id, "so_hieu": so_hieu, "start": s, "end": e,
                                    "text": text[s:e], "dieu": dieu}, ensure_ascii=False) + "\n")
                total += 1
    print(f"{len(docs)} văn bản, {nchar} ký tự, {total} chunk -> {HERE / 'chunks.jsonl'}")


if __name__ == "__main__":
    main()
