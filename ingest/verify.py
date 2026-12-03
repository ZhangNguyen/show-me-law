"""Kiểm M1: so ingest/out/legalrag.sqlite với CODE GỐC trong experiments/ (không import module nào của ingest/),
phát lại các lô SQL vào DB trống, và thử nạp tăng dần. Chạy: python ingest/verify.py [--out DIR]"""
import argparse, ast, glob, hashlib, json, os, re, shutil, sqlite3, subprocess, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.dont_write_bytecode = True
sys.path = [os.path.join(ROOT, "scripts", "eval"), os.path.join(ROOT, "experiments", "H", "vendor")] + [p for p in sys.path if os.path.abspath(p or ".") != HERE]
import exp1_bm25 as E, f_tree as T
from extract import extract

def original(path, names):
    src = open(os.path.join(ROOT, path), encoding="utf-8").read(); ns = {"re": re}
    for n in ast.parse(src).body:
        nm = getattr(n, "name", None) or (n.targets[0].id if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) else None)
        if nm in names: exec(ast.get_source_segment(src, n), ns)
    return ns

TABLES = ["documents", "doc_folded", "nodes", "chunks", "slices", "links", "doc_mentions", "footnotes", "chunks_fts", "slices_fts"]
def dump(db, t):
    cols = "rowid, *" if t.endswith("_fts") else "*"
    return sorted(db.execute(f"SELECT {cols} FROM {t}").fetchall(), key=repr)

def replay(out):
    mem = sqlite3.connect(":memory:")
    for f in sorted(glob.glob(os.path.join(out, "batch-*.sql"))): mem.executescript(open(f, encoding="utf-8").read())
    return mem

def check(name, ok, info=""):
    print(("ĐẠT  " if ok else "LỖI  ") + name, info)
    if not ok: check.failed += 1
check.failed = 0

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default=os.path.join(HERE, "out")); a = ap.parse_args()
    db = sqlite3.connect(os.path.join(a.out, "legalrag.sqlite"))
    make_slices = original("experiments/H/h_core.py", ["KHOAN", "make_slices"])["make_slices"]
    GP = original("experiments/H/vendor/g_pipeline.py", ["EFFECT", "ISSUE", "AMENDING", "OPS", "P", "PROVINCES", "OLD_TO_NEW", "fold"])
    GP["fold"].__globals__["T"] = T
    XREF = original("experiments/H/vendor/exp9_context.py", ["XREF"])["XREF"]

    files = sorted(glob.glob(os.path.join(ROOT, "data", "raw", "*.docx")))
    bad = {k: 0 for k in ("chunk", "node", "slice", "special", "amend", "xref")}
    all_sha, n_slice, n_xref = [], 0, 0
    fts_c, fts_s = [], []
    fulls, got_vocab = {}, {r[0] for r in db.execute("SELECT word FROM vocab")}
    bad.update(full=0, footnote=0, province=0)
    for f in files:
        d = E.parse_doc(os.path.basename(f), extract(f)); t = T.parse(f); k = d["key"]
        got = db.execute("SELECT text, dieu FROM chunks WHERE doc_id=? ORDER BY ord", (k,)).fetchall()
        want = [(c["text"][:6000], c["dieu"] or "") for c in d["chunks"]]
        bad["chunk"] += got != want
        all_sha += [hashlib.sha1(x[0].encode()).hexdigest() for x in want]
        nodes = db.execute("SELECT kind, article, path, text, node_id FROM nodes WHERE doc_id=? ORDER BY ord", (k,)).fetchall()
        bad["node"] += [x[:4] for x in nodes] != [(n["kind"], n["article"], n["path"], n["text"]) for n in t["nodes"]]
        want_sl = [(nodes[i][4], j, s) for i, n in enumerate(t["nodes"]) if n["kind"] not in ("preamble", "tail", "subsec") and n["text"] for j, s in enumerate(make_slices(n))]
        got_sl = db.execute("SELECT node_id, j, text FROM slices WHERE doc_id=? ORDER BY slice_id", (k,)).fetchall()
        bad["slice"] += got_sl != want_sl; n_slice += len(want_sl)
        full = "\n".join(n["text"] for n in t["nodes"]); fulls[k] = full
        sf, hd, ft, ch, pv = db.execute("SELECT f.folded, d.header, d.full, d.chars, d.province FROM documents d JOIN doc_folded f USING(doc_id) WHERE d.doc_id=?", (k,)).fetchone()
        bad["full"] += (sf, hd, ft, ch) != (GP["fold"](full), t["nodes"][0]["text"][:1500], full if len(full) <= GP["P"]["SHORT"] else "", len(full))
        fn = {m.group(1): l for l in full.split("\n") for m in [re.match(r"^\[(\d+)\]", l)] if m}
        bad["footnote"] += dict(db.execute("SELECT num, line FROM footnotes WHERE doc_id=?", (k,))) != fn
        head = GP["fold"](" ".join(t["nodes"][0]["lines"][:3])); want_pv = None
        if re.search(r"UBND|SGDDT|UY BAN NHAN DAN", GP["fold"](d["so_hieu"] + " " + head).upper()):
            want_pv = next((x for x in GP["PROVINCES"] + list(GP["OLD_TO_NEW"]) if GP["fold"](x) in head), None)
        bad["province"] += pv != want_pv
        fts_c += [(" ".join(E.toks(c["text"])), k) for c in d["chunks"]]
        fts_s += [(" ".join(E.toks(n["lines"][0][:200] + "\n" + s)), k) for n in t["nodes"] if n["kind"] not in ("preamble", "tail", "subsec") and n["text"] for s in make_slices(n)]
        main_ = [n for n in t["nodes"] if n["kind"] == "dieu" and n["sub"] is None]
        eff = next((n for n in reversed(main_) if GP["EFFECT"].search(n["lines"][0])), None)
        iss = next((n for n in main_ if GP["ISSUE"].search(n["lines"][0])), None)
        want_sp = [x["text"] for i, x in enumerate((iss, eff)) if x is not None and not (i == 1 and x is iss)]
        special, amend = db.execute("SELECT special, amend_ops FROM documents WHERE doc_id=?", (k,)).fetchone()
        bad["special"] += [db.execute("SELECT text FROM nodes WHERE node_id=?", (i,)).fetchone()[0] for i in json.loads(special)] != want_sp
        ty = " ".join(l for l in t["nodes"][0]["lines"][:15] if l.isupper() and len(l) > 8)
        ls = [(n, l) for n in main_ for l in n["lines"] if GP["OPS"].match(l)] if GP["AMENDING"].search(ty) else []
        bad["amend"] += amend != "\n".join(f"[{n['article']}] {l}" for n, l in ls)[:GP["P"]["OPSCAP"]]
        # dẫn chiếu: dựng lại g_pipeline.xref_units chỉ từ bảng links, so với tính trực tiếp trên chữ
        units = {}
        for ci, c in enumerate(d["chunks"]): units.setdefault(c["dieu"] or f"#{ci}", []).append(c["text"][:6000])
        keys = list(units)
        for s in range(len(keys)):
            top = keys[s:s + 3]
            want_x = [f"Điều {n}" for u in top for n in XREF.findall(" ".join(units[u]))]
            if not top[0].startswith("#"): want_x += [u for u in keys if re.search(rf"\b{top[0]}\b", " ".join(units[u]))]
            want_x = [x for x in dict.fromkeys(want_x) if x in units and x not in top][:3]
            got_x = [r[0] for u in top for r in db.execute("SELECT dst_dieu FROM links WHERE doc_id=? AND src_unit=? AND internal=1 ORDER BY ord", (k, u))]
            if not top[0].startswith("#"):
                got_x += [r[0] for r in db.execute("SELECT l.src_unit FROM links l JOIN chunks c ON c.doc_id=l.doc_id AND c.unit=l.src_unit WHERE l.doc_id=? AND l.dst_dieu=? GROUP BY l.src_unit ORDER BY MIN(c.ord)", (k, top[0]))]
            got_x = [x for x in dict.fromkeys(got_x) if x in units and x not in top][:3]
            bad["xref"] += got_x != want_x; n_xref += 1

    keys_ = set(fulls)
    want_refs = {(k, o) for k, t in fulls.items() for o in ({E.norm_num(m.group(0)) for m in E.NUM_RE.finditer(t)} & keys_) - {k}}
    got_refs = set(db.execute("SELECT m.doc_id, m.obj_id FROM doc_mentions m JOIN documents d ON d.doc_id=m.obj_id"))
    check("quan hệ nhắc số hiệu giống g_pipeline.refs", got_refs == want_refs, f"{len(want_refs)} cặp")
    check("bảng từ vựng giống g_pipeline.vocab", got_vocab == {w for t in fulls.values() for w in re.findall(r"\w+", t.lower())}, f"{len(got_vocab)} từ")
    check("toàn văn, header, bản bỏ dấu", not bad["full"], f"lệch: {bad['full']}")
    check("chú thích VBHN", not bad["footnote"], f"lệch: {bad['footnote']}")
    check("tỉnh của văn bản địa phương", not bad["province"], f"lệch: {bad['province']}")
    for tb, want in (("chunks_fts", fts_c), ("slices_fts", fts_s)):
        check(f"{tb} = âm tiết + cặp âm tiết (như đã đo ở M2)", db.execute(f"SELECT text, doc_id FROM {tb} ORDER BY rowid").fetchall() == want, f"{len(want)} dòng")
    sys.path.append(os.path.join(ROOT, "experiments", "M2"))
    from fts_eval import FTS
    ref = FTS("merged", [c["text"] for f in files for c in E.parse_doc(os.path.basename(f), extract(f))["chunks"]], [k for _, k in fts_c], [])
    first_id = db.execute("SELECT MIN(chunk_id) FROM chunks").fetchone()[0]
    qs = [json.loads(l)["question"] for l in open(os.path.join(ROOT, "data", "eval", "legal_benchmark_v2.jsonl"), encoding="utf-8") if l.strip()]
    def top(q):
        match = " OR ".join(f'"{x}"' for x in dict.fromkeys(E.toks(q)))
        return [r[0] - first_id for r in db.execute("SELECT rowid FROM chunks_fts WHERE chunks_fts MATCH ? ORDER BY bm25(chunks_fts), rowid LIMIT 100", (match,))]
    diff_q = sum(top(q) != [i for i, _ in ref.search(q, 100)] for q in qs)
    check("tìm trên DB đã nạp ra cùng thứ hạng với bản đo M2", not diff_q, f"{len(qs)} câu, lệch: {diff_q}")
    check("chunk giống parse_doc gốc", not bad["chunk"], f"{len(all_sha)} chunk, văn bản lệch: {bad['chunk']}")
    meta = [json.loads(l)["sha1"] for l in open(os.path.join(ROOT, "data", "index", "bge-m3", "meta.jsonl"), encoding="utf-8")]
    check("sha1 chunk khớp meta.jsonl", all_sha == meta, f"{len(meta)}")
    check("cây node giống f_tree gốc", not bad["node"], f"văn bản lệch: {bad['node']}")
    check("slice giống make_slices gốc", not bad["slice"], f"{n_slice} slice, văn bản lệch: {bad['slice']}")
    check("Điều ban hành/hiệu lực giống g_pipeline", not bad["special"], f"lệch: {bad['special']}")
    check("khối thao tác sửa đổi giống g_pipeline", not bad["amend"], f"lệch: {bad['amend']}")
    check("dẫn chiếu dựng từ bảng links giống xref_units", not bad["xref"], f"{n_xref} trường hợp, lệch: {bad['xref']}")
    M = np.load(os.path.join(ROOT, "data", "index", "bge-m3", "vectors.npy"))
    first = os.path.join(a.out, "batch-0001.vectors.ndjson")
    V = [json.loads(l) for l in open(first, encoding="utf-8")]
    ids = [str(r[0]) for r in db.execute("SELECT chunk_id FROM chunks ORDER BY chunk_id")]
    check("vector đúng chunk", [v["id"] for v in V] == ids and np.abs(np.array([v["values"] for v in V]) - M).max() < 1e-5, f"{len(V)}")
    mem = replay(a.out)
    diff = [t for t in TABLES if dump(mem, t) != dump(db, t)]
    check("phát lại lô SQL vào DB trống ra đúng DB local", not diff, str(diff))

    with tempfile.TemporaryDirectory() as tmp:
        raw, out = os.path.join(tmp, "raw"), os.path.join(tmp, "out"); os.makedirs(raw)
        for f in files[:-1]: shutil.copy(f, raw)
        run = lambda: json.loads(subprocess.run([sys.executable, "-B", os.path.join(HERE, "build.py"), "--raw", raw, "--out", out], capture_output=True, text=True, check=True).stdout)
        r1 = run(); shutil.copy(files[-1], raw); r2 = run(); r3 = run()
        check("thêm 1 văn bản chỉ nạp 1 văn bản", r2["added"] == 1 and r2["unchanged"] == r1["added"], json.dumps(r2))
        check("chạy lại không đổi gì", r3["added"] == 0, json.dumps(r3))
        s = sqlite3.connect(os.path.join(out, "legalrag.sqlite"))
        k = s.execute("SELECT doc_id FROM documents ORDER BY doc_id LIMIT 1").fetchone()[0]
        n_before = s.execute("SELECT COUNT(*) FROM chunks WHERE doc_id=?", (k,)).fetchone()[0]
        s.execute("UPDATE documents SET content_hash='x' WHERE doc_id=?", (k,)); s.commit()
        r4 = run()
        m = replay(out)
        diff = [t for t in TABLES if dump(m, t) != dump(s, t)]
        check("văn bản đổi nội dung thì thay đúng dữ liệu cũ", r4["added"] == 1 and r4["deleted_chunks"] == n_before and not diff, json.dumps(r4) + str(diff))
        s.close(); m.close()

    total = db.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
    un = db.execute("SELECT c.doc_id, c.dieu FROM chunks c WHERE c.node_id IS NULL").fetchall()
    print(f"\nchunk không nối được vào node: {len(un)}/{total} (có số Điều: {sum(bool(d) for _, d in un)}, không có: {sum(not d for _, d in un)}), ở {len({k for k, _ in un})} văn bản")
    print("số dòng:", {t: db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in TABLES[:-2] + ["vocab"]})
    sys.exit(1 if check.failed else 0)

if __name__ == "__main__":
    main()
