"""M1: docx -> D1 (SQL theo lô) + Vectorize (NDJSON theo lô). Chạy lại chỉ xử lý văn bản mới hoặc đã đổi.

  python ingest/build.py                 # nạp data/raw vào ingest/out/
  python ingest/build.py --raw DIR --out DIR

Trạng thái nằm ở out/legalrag.sqlite (bản sao local của D1). Mỗi lần có thay đổi sinh out/batch-NNNN.sql,
batch-NNNN.vectors.ndjson và (nếu có chunk bị thay) batch-NNNN.delete_ids.txt; áp lên Cloudflare theo đúng thứ tự.
"""
import argparse, glob, hashlib, json, os, re, sqlite3, sys, urllib.request
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import chunking as C, tree as T
from extract import extract

VERSION = "3"  # đổi khi logic parse đổi -> mọi văn bản được nạp lại
PIECE = 10000  # D1 giới hạn 100 KB mỗi câu SQL; chuỗi dài được nối dần

def terms(s):  # nội dung chỉ mục từ khóa: âm tiết + cặp âm tiết (đo ở experiments/M2)
    return " ".join(C.toks(s))

SCHEMA = [
    "CREATE TABLE IF NOT EXISTS documents(doc_id TEXT PRIMARY KEY, so_hieu TEXT, file TEXT, content_hash TEXT, head TEXT, header TEXT, "
    "full TEXT, chars INTEGER, province TEXT, is_vbhn INTEGER, has_dieu INTEGER, special TEXT, amend_ops TEXT)",
    "CREATE TABLE IF NOT EXISTS doc_folded(doc_id TEXT PRIMARY KEY, folded TEXT)",
    "CREATE TABLE IF NOT EXISTS nodes(node_id INTEGER PRIMARY KEY AUTOINCREMENT, doc_id TEXT, ord INTEGER, kind TEXT, sub TEXT, article TEXT, "
    "path TEXT, label TEXT, text TEXT, flat TEXT, rows TEXT)",
    "CREATE INDEX IF NOT EXISTS nodes_doc ON nodes(doc_id, ord)",
    "CREATE TABLE IF NOT EXISTS chunks(chunk_id INTEGER PRIMARY KEY AUTOINCREMENT, doc_id TEXT, node_id INTEGER, ord INTEGER, unit TEXT, dieu TEXT, text TEXT, sha1 TEXT)",
    "CREATE INDEX IF NOT EXISTS chunks_unit ON chunks(doc_id, unit)",
    "CREATE TABLE IF NOT EXISTS slices(slice_id INTEGER PRIMARY KEY AUTOINCREMENT, doc_id TEXT, node_id INTEGER, j INTEGER, text TEXT)",
    "CREATE INDEX IF NOT EXISTS slices_doc ON slices(doc_id)",
    "CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(text, doc_id UNINDEXED, tokenize=\"unicode61 remove_diacritics 0 tokenchars '_'\")",
    "CREATE VIRTUAL TABLE IF NOT EXISTS slices_fts USING fts5(text, doc_id UNINDEXED, tokenize=\"unicode61 remove_diacritics 0 tokenchars '_'\")",
    # mọi 'Điều N' trong từng unit; internal=1 và ord>=0 nếu khớp regex XREF (không trỏ sang văn bản khác)
    "CREATE TABLE IF NOT EXISTS links(doc_id TEXT, src_unit TEXT, dst_dieu TEXT, ord INTEGER, internal INTEGER)",
    "CREATE INDEX IF NOT EXISTS links_doc ON links(doc_id, src_unit)",
    "CREATE TABLE IF NOT EXISTS doc_mentions(doc_id TEXT, obj_id TEXT)",  # số hiệu được nhắc; nối với documents lúc truy vấn
    "CREATE INDEX IF NOT EXISTS mentions_doc ON doc_mentions(doc_id)",
    "CREATE INDEX IF NOT EXISTS mentions_obj ON doc_mentions(obj_id)",
    "CREATE TABLE IF NOT EXISTS footnotes(doc_id TEXT, num TEXT, line TEXT)",
    "CREATE INDEX IF NOT EXISTS footnotes_doc ON footnotes(doc_id, num)",
    "CREATE TABLE IF NOT EXISTS vocab(word TEXT PRIMARY KEY) WITHOUT ROWID",  # chỉ thêm, không xóa
    "CREATE TABLE IF NOT EXISTS spend_daily(day TEXT PRIMARY KEY, usd REAL)",  # Worker ghi chi phí LLM theo ngày
    "CREATE TABLE IF NOT EXISTS ip_daily(day TEXT, ip TEXT, n INTEGER, PRIMARY KEY(day, ip))",  # số câu mỗi IP (đã băm)
]

def lit(v):
    if v is None: return "NULL"
    if isinstance(v, (int, float)): return str(v)
    return "'" + str(v).replace("\x00", "").replace("'", "''") + "'"

class Writer:
    """Ghi vào sqlite local và đồng thời ghi lại đúng câu SQL đó cho D1."""
    def __init__(s, db): s.db, s.log = db, []
    def run(s, sql): s.db.execute(sql); s.log.append(sql + ";")
    def insert(s, table, row, key=None):
        long = {k: v for k, v in row.items() if isinstance(v, str) and len(v) > PIECE}
        vals = {k: (v[:PIECE] if k in long else v) for k, v in row.items()}
        s.run(f"INSERT INTO {table}({','.join(vals)}) VALUES({','.join(lit(v) for v in vals.values())})")
        for k, v in long.items():
            assert key, (table, k)
            for i in range(PIECE, len(v), PIECE):
                s.run(f"UPDATE {table} SET {k} = {k} || {lit(v[i:i + PIECE])} WHERE {key} = {lit(row[key])}")

def province(so_hieu, nodes):  # None = văn bản trung ương; '' = địa phương nhưng không rõ tỉnh (g_pipeline.World)
    head = C.fold(" ".join(nodes[0]["lines"][:3]))
    if not re.search(r"UBND|SGDDT|UY BAN NHAN DAN", C.fold(so_hieu + " " + head).upper()): return None
    return next((p for p in C.PROVINCES + list(C.OLD_TO_NEW) if C.fold(p) in head), "")

def special(nodes):  # chỉ số node Điều ban hành và Điều hiệu lực (g_pipeline.World.special)
    main = [(i, n) for i, n in enumerate(nodes) if n["kind"] == "dieu" and n["sub"] is None]
    eff = next((i for i, n in reversed(main) if C.EFFECT.search(n["lines"][0])), None)
    iss = next((i for i, n in main if C.ISSUE.search(n["lines"][0])), None)
    return [x for k, x in enumerate((iss, eff)) if x is not None and not (k == 1 and x == iss)]

def amend_ops(nodes):  # khối 'thao tác sửa đổi' của văn bản sửa đổi, bổ sung
    ty = " ".join(l for l in nodes[0]["lines"][:15] if l.isupper() and len(l) > 8)
    if not C.AMENDING.search(ty): return ""
    ls = [(n, l) for n in nodes if n["kind"] == "dieu" and n["sub"] is None for l in n["lines"] if C.OPS.match(l)]
    return "\n".join(f"[{n['article']}] {l}" for n, l in ls)[:4000]

def link_node(dieu, text, nodes, flats):
    """chỉ số node chứa chunk, hoặc None nếu không chắc (không đoán)."""
    body = [T.flat(l) for l in text.split("\n")[1:]]
    probes = [l[:200] for l in body if len(l) >= 20][:6]
    cands = [i for i, n in enumerate(nodes) if n["kind"] != "subsec" and (not dieu or (n["kind"] == "dieu" and n["article"] == dieu))]
    if dieu and len(cands) == 1: return cands[0]
    if not probes: return None
    score = {i: sum(p in flats[i] for p in probes) for i in cands}
    best = max(score.values(), default=0)
    top = [i for i, v in score.items() if v == best]
    return top[0] if best and len(top) == 1 else None

def add_doc(w, path, digest):
    text = extract(path); d = C.parse_doc(os.path.basename(path), text); t = T.parse(path)
    k, nodes = d["key"], t["nodes"]
    full = "\n".join(n["text"] for n in nodes)
    flats = [T.flat(n["text"]) for n in nodes]
    node_ids = []
    for i, n in enumerate(nodes):
        nid = (w.db.execute("SELECT seq FROM sqlite_sequence WHERE name='nodes'").fetchone() or [0])[0] + 1
        w.insert("nodes", {"node_id": nid, "doc_id": k, "ord": i, "kind": n["kind"], "sub": n["sub"], "article": n["article"], "path": n["path"],
                           "label": n["label"], "text": n["text"], "flat": flats[i].lower(),
                           "rows": json.dumps(n["rows"], ensure_ascii=False) if n["rows"] else None}, key="node_id")
        node_ids.append(nid)
    w.insert("documents", {"doc_id": k, "so_hieu": d["so_hieu"], "file": os.path.basename(path), "content_hash": digest, "head": d["head"],
                           "header": nodes[0]["text"][:1500], "full": full if len(full) <= 12000 else "", "chars": len(full),
                           "province": province(d["so_hieu"], nodes), "is_vbhn": int(t["is_vbhn"]), "has_dieu": int(bool(t["main_dieus"])),
                           "special": json.dumps([node_ids[i] for i in special(nodes)]), "amend_ops": amend_ops(nodes)}, key="doc_id")
    w.insert("doc_folded", {"doc_id": k, "folded": C.fold(full)}, key="doc_id")

    chunk_rows, units, unlinked = [], {}, 0
    for ci, c in enumerate(d["chunks"]):
        body = c["text"][:6000]; dieu = c["dieu"] or ""; unit = dieu or f"#{ci}"
        i = link_node(dieu, body, nodes, flats); unlinked += i is None
        cid = (w.db.execute("SELECT seq FROM sqlite_sequence WHERE name='chunks'").fetchone() or [0])[0] + 1
        sha = hashlib.sha1(body.encode("utf-8")).hexdigest()
        w.insert("chunks", {"chunk_id": cid, "doc_id": k, "node_id": None if i is None else node_ids[i], "ord": ci, "unit": unit,
                            "dieu": dieu, "text": body, "sha1": sha})
        w.insert("chunks_fts", {"rowid": cid, "text": terms(c["text"]), "doc_id": k}, key="rowid")
        units.setdefault(unit, []).append(body)
        chunk_rows.append((cid, k, sha, body))
    for unit, texts in units.items():
        joined = " ".join(texts)
        internal = {n: o for o, n in enumerate(dict.fromkeys(C.XREF.findall(joined)))}  # thứ tự như g_pipeline.xref_units
        for num in dict.fromkeys(re.findall(r"\bĐiều\s+(\d+[a-zđ]?)\b", joined)):
            w.insert("links", {"doc_id": k, "src_unit": unit, "dst_dieu": f"Điều {num}", "ord": internal.get(num, -1), "internal": int(num in internal)})

    n_slices = 0
    for i, n in enumerate(nodes):
        if n["kind"] in ("preamble", "tail", "subsec") or not n["text"]: continue
        for j, s in enumerate(C.make_slices(n)):
            sid = (w.db.execute("SELECT seq FROM sqlite_sequence WHERE name='slices'").fetchone() or [0])[0] + 1
            w.insert("slices", {"slice_id": sid, "doc_id": k, "node_id": node_ids[i], "j": j, "text": s}, key="slice_id")
            w.insert("slices_fts", {"rowid": sid, "text": terms(n["lines"][0][:200] + "\n" + s), "doc_id": k}, key="rowid")
            n_slices += 1

    for obj in dict.fromkeys(C.norm_num(m.group(0)) for m in C.NUM_RE.finditer(full)):
        if obj != k: w.insert("doc_mentions", {"doc_id": k, "obj_id": obj})
    notes = {m.group(1): l for l in full.split("\n") for m in [re.match(r"^\[(\d+)\]", l)] if m}
    for num, l in notes.items(): w.insert("footnotes", {"doc_id": k, "num": num, "line": l[:PIECE]})
    for word in sorted(set(re.findall(r"\w+", full.lower()))):
        if not w.db.execute("SELECT 1 FROM vocab WHERE word=?", (word,)).fetchone(): w.insert("vocab", {"word": word})
    return chunk_rows, unlinked, n_slices

def remove_doc(w, k):
    old = [r[0] for r in w.db.execute("SELECT chunk_id FROM chunks WHERE doc_id=?", (k,))]
    w.run(f"DELETE FROM chunks_fts WHERE rowid IN (SELECT chunk_id FROM chunks WHERE doc_id={lit(k)})")
    w.run(f"DELETE FROM slices_fts WHERE rowid IN (SELECT slice_id FROM slices WHERE doc_id={lit(k)})")
    for tb in ("documents", "doc_folded", "nodes", "chunks", "slices", "links", "doc_mentions", "footnotes"):
        w.run(f"DELETE FROM {tb} WHERE doc_id={lit(k)}")
    return old

def vectors_for(chunks):
    """dùng lại vector bge-m3 đã có theo sha1; chunk mới thì embed bằng Workers AI (cần biến môi trường)."""
    have, idx = {}, os.path.join(ROOT, "data", "index", "bge-m3")
    M = np.load(os.path.join(idx, "vectors.npy"))
    for i, l in enumerate(open(os.path.join(idx, "meta.jsonl"), encoding="utf-8")): have[json.loads(l)["sha1"]] = M[i]
    todo = [c for c in chunks if c[2] not in have]
    if todo:
        acc, tok = os.environ.get("CLOUDFLARE_ACCOUNT_ID"), os.environ.get("CLOUDFLARE_API_TOKEN")
        if not (acc and tok):
            sys.exit(f"{len(todo)} chunk mới chưa có vector. Đặt CLOUDFLARE_ACCOUNT_ID và CLOUDFLARE_API_TOKEN (quyền Workers AI) rồi chạy lại.")
        url = f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/@cf/baai/bge-m3"
        for i in range(0, len(todo), 16):
            part = todo[i:i + 16]
            req = urllib.request.Request(url, json.dumps({"text": [c[3] for c in part]}).encode(), {"Authorization": "Bearer " + tok, "Content-Type": "application/json"})
            for c, v in zip(part, json.load(urllib.request.urlopen(req, timeout=120))["result"]["data"]):
                v = np.array(v, dtype=np.float32); have[c[2]] = v / np.linalg.norm(v)
    return [have[c[2]] for c in chunks], len(todo)

def build(raw, out):
    os.makedirs(out, exist_ok=True)
    db = sqlite3.connect(os.path.join(out, "legalrag.sqlite"))
    try:
        w = Writer(db)
        for s in SCHEMA: w.run(s)
        added, deleted, chunks, unlinked, slices, skipped, seen = [], [], [], 0, 0, 0, {}
        for path in sorted(glob.glob(os.path.join(raw, "*.docx"))):
            digest = hashlib.sha1(VERSION.encode() + open(path, "rb").read()).hexdigest()
            k = C.parse_doc(os.path.basename(path), extract(path))["key"]
            if not k: sys.exit(f"{os.path.basename(path)}: không đọc được số hiệu")
            if k in seen: sys.exit(f"Trùng số hiệu {k}: {seen[k]} và {os.path.basename(path)}")
            seen[k] = os.path.basename(path)
            old = db.execute("SELECT content_hash FROM documents WHERE doc_id=?", (k,)).fetchone()
            if old and old[0] == digest: skipped += 1; continue
            if old: deleted += remove_doc(w, k)
            c, u, s = add_doc(w, path, digest)
            added.append(k); chunks += c; unlinked += u; slices += s
        report = {"added": len(added), "unchanged": skipped, "chunks": len(chunks), "unlinked_chunks": unlinked, "slices": slices,
                  "deleted_chunks": len(deleted)}
        if not added: db.rollback(); return report
        assert max(len(q.encode()) for q in w.log) < 95_000, "câu SQL quá 100 KB của D1"
        vecs, report["embedded_new"] = vectors_for(chunks)  # lỗi ở đây thì rollback, không để trạng thái dở
        n = 1 + len(glob.glob(os.path.join(out, "batch-*.sql")))
        base = os.path.join(out, f"batch-{n:04d}")
        with open(base + ".sql", "w", encoding="utf-8", newline="\n") as f: f.write("\n".join(w.log) + "\n")
        with open(base + ".vectors.ndjson", "w", encoding="utf-8", newline="\n") as f:
            for (cid, k, _, _), v in zip(chunks, vecs):
                f.write(json.dumps({"id": str(cid), "values": [round(float(x), 6) for x in v], "metadata": {"doc": k}}, ensure_ascii=False) + "\n")
        if deleted:
            with open(base + ".delete_ids.txt", "w") as f: f.write("\n".join(map(str, deleted)) + "\n")
        db.commit()
        report.update(batch=os.path.basename(base), statements=len(w.log), sql_mb=round(os.path.getsize(base + ".sql") / 1e6, 1),
                      max_stmt_kb=round(max(len(s.encode()) for s in w.log) / 1000, 1))
        return report
    finally:
        db.close()

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=os.path.join(ROOT, "data", "raw")); ap.add_argument("--out", default=os.path.join(HERE, "out"))
    a = ap.parse_args()
    print(json.dumps(build(a.raw, a.out), ensure_ascii=False))
