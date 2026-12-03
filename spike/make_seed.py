"""Tao du lieu cho ban do thu: spike/data/seed.sql (D1) va spike/data/vectors.ndjson (Vectorize).
Dung lai chunk va vector bge-m3 co san; kiem sha1 tung chunk voi data/index/bge-m3/meta.jsonl."""
import sys, os, re, glob, json, hashlib
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
sys.path[:0] = [os.path.join(ROOT, "scripts", "eval"), os.path.join(ROOT, "experiments", "H", "vendor")]
import exp1_bm25 as E, f_tree as T
from extract import extract

OUT = os.path.join(ROOT, "spike", "data")
KHOAN = re.compile(r"^(\d+)\.\s")

def make_slices(n):  # chep tu experiments/H/h_core.py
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

def q(s): return "'" + str(s).replace("\x00", "").replace("'", "''") + "'"

files = sorted(glob.glob(os.path.join(ROOT, "data", "raw", "*.docx")))
M = np.load(os.path.join(ROOT, "data", "index", "bge-m3", "vectors.npy"))
meta = [json.loads(l) for l in open(os.path.join(ROOT, "data", "index", "bge-m3", "meta.jsonl"), encoding="utf-8")]

sql = ["DROP TABLE IF EXISTS chunks_fts;", "DROP TABLE IF EXISTS slices_fts;", "DROP TABLE IF EXISTS chunks;", "DROP TABLE IF EXISTS docs;",
       "CREATE TABLE docs(doc TEXT PRIMARY KEY, so_hieu TEXT, header TEXT, chars INTEGER, full TEXT);",
       "CREATE TABLE chunks(id INTEGER PRIMARY KEY, doc TEXT, dieu TEXT, text TEXT);",
       "CREATE INDEX chunks_unit ON chunks(doc, dieu);",
       "CREATE VIRTUAL TABLE chunks_fts USING fts5(text, content='chunks', content_rowid='id', tokenize='unicode61 remove_diacritics 0');",
       "CREATE VIRTUAL TABLE slices_fts USING fts5(text, doc UNINDEXED, tokenize='unicode61 remove_diacritics 0');"]
row, n_slices, vec = 0, 0, open(os.path.join(OUT, "vectors.ndjson"), "w", encoding="utf-8")
for f in files:
    d = E.parse_doc(os.path.basename(f), extract(f)); tree = T.parse(f)
    full = "\n".join(n["text"] for n in tree["nodes"])
    sql.append(f"INSERT INTO docs VALUES({q(d['key'])},{q(d['so_hieu'])},{q(tree['nodes'][0]['text'][:800])},{len(full)},{q(full if len(full) <= 12000 else '')});")
    for c in d["chunks"]:
        text = c["text"][:6000]
        assert hashlib.sha1(text.encode("utf-8")).hexdigest() == meta[row]["sha1"], f"chunk {row} khong khop vector"
        dieu = c["dieu"] or f"#{row}"
        sql.append(f"INSERT INTO chunks VALUES({row},{q(d['key'])},{q(dieu)},{q(text)});")
        vec.write(json.dumps({"id": str(row), "values": [round(float(x), 6) for x in M[row]], "metadata": {"doc": d["key"]}}, ensure_ascii=False) + "\n")
        row += 1
    for n in tree["nodes"]:
        if n["kind"] in ("preamble", "tail", "subsec") or not n["text"]: continue
        for s in make_slices(n):
            sql.append(f"INSERT INTO slices_fts(text, doc) VALUES({q((n['lines'][0][:200] + chr(10) + s)[:1500])},{q(d['key'])});"); n_slices += 1
sql.append("INSERT INTO chunks_fts(chunks_fts) VALUES('rebuild');")
vec.close()
assert row == len(M) == len(meta)
open(os.path.join(OUT, "seed.sql"), "w", encoding="utf-8").write("\n".join(sql) + "\n")
print({"docs": len(files), "chunks": row, "slices": n_slices,
       "seed_mb": round(os.path.getsize(os.path.join(OUT, "seed.sql")) / 1e6, 1),
       "vectors_mb": round(os.path.getsize(os.path.join(OUT, "vectors.ndjson")) / 1e6, 1),
       "max_stmt_kb": round(max(len(s.encode()) for s in sql) / 1000, 1)})
