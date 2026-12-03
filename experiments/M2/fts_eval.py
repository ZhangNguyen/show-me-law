r"""M2: thay BM25 viết bằng Python bằng SQLite FTS5 (bộ tìm từ khóa của D1) thì ngữ cảnh lấy ra có kém đi không.
0 lần gọi LLM, 0 lần gọi mạng (vector câu hỏi đọc từ cache bge-m3). Đường truy xuất = lượt 1 và lượt 2 của S-J60 (D6/final).

  python experiments/M2/fts_eval.py run base|words|bigram2|merged     (mỗi lần một phương án, ghi runs/<tên>.json)
  python experiments/M2/fts_eval.py report

base    : BM25 Python đã đo (âm tiết + cặp âm tiết)
words   : FTS5 unicode61, chỉ âm tiết
bigram2 : FTS5 hai cột: âm tiết, cặp âm tiết
merged  : FTS5 một cột chứa cả âm tiết và cặp âm tiết (giống cách tính độ dài của BM25 Python)
"""
import os, sys, re, io, json, glob, math, time, shutil, sqlite3, tempfile, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
RUNS = os.path.join(HERE, "runs")
SETS = ["legal_benchmark_v2", "legal_benchmark_complex", "holdout_blind", "holdout2_blind", "holdout3_blind", "holdout4_blind",
        "holdout5_blind", "holdout6_blind", "holdout7_blind"]
VARIANTS = ["base", "words", "bigram2", "merged"]

def load_code():
    """chép code đã đo sang thư mục tạm, chỉ đổi đường dẫn C:\\LegalRAG viết cứng (không sửa file gốc)."""
    tmp = tempfile.mkdtemp(prefix="m2src_")
    def fix(m): return repr(os.path.join(ROOT, *[p for p in m.group(1).split("\\") if p]))
    for rel in ["scripts/eval/extract.py", "experiments/H/h_core.py", "experiments/D6/final/final_core.py", "experiments/D6/final/llm.py",
                "experiments/D6/final/cfg_A3.json"] + ["experiments/H/vendor/" + os.path.basename(f) for f in glob.glob(os.path.join(ROOT, "experiments/H/vendor/*.py"))]:
        s = io.open(os.path.join(ROOT, rel), encoding="utf-8").read()
        s = s.replace('r"\\*.docx"', '"/*.docx"')
        s = re.sub(r'r"C:\\LegalRAG((?:\\[^"\\]+)*)"', fix, s)
        if rel.endswith("final_core.py"):  # cfg đóng băng của D4 nằm trong repo, các file khác nằm trong thư mục tạm
            s = s.replace('os.path.join(H_DIR, "runs", "FROZEN_d4.json")', repr(os.path.join(ROOT, "experiments", "H", "runs", "FROZEN_d4.json")))
            s = s.replace("H_DIR = " + repr(os.path.join(ROOT, "experiments", "H")), "H_DIR = " + repr(os.path.join(tmp, "experiments", "H")))
        dst = os.path.join(tmp, rel); os.makedirs(os.path.dirname(dst), exist_ok=True)
        io.open(dst, "w", encoding="utf-8").write(s)
    sys.path.insert(0, os.path.join(tmp, "experiments", "D6", "final"))
    import final_core as F
    return F, tmp

class FTS:
    """thay E.BM25: cùng giao diện search(q, k, allow) -> [(i, điểm)]"""
    def __init__(s, mode, texts, keys, meta):
        s.mode, s.meta = mode, meta
        s.db = sqlite3.connect(":memory:")
        tok = "tokenize=\"unicode61 remove_diacritics 0 tokenchars '_'\""
        s.db.execute(f"CREATE VIRTUAL TABLE t USING fts5(w, {'b, ' if mode == 'bigram2' else ''}key UNINDEXED, {tok})")
        for i, (x, k) in enumerate(zip(texts, keys)):
            w, b = s.split(x)
            if mode == "words": s.db.execute("INSERT INTO t(rowid,w,key) VALUES(?,?,?)", (i, " ".join(w), k))
            elif mode == "merged": s.db.execute("INSERT INTO t(rowid,w,key) VALUES(?,?,?)", (i, " ".join(w + b), k))
            else: s.db.execute("INSERT INTO t(rowid,w,b,key) VALUES(?,?,?,?)", (i, " ".join(w), " ".join(b), k))
    @staticmethod
    def split(x):
        w = re.findall(r"\w+", unicodedata.normalize("NFC", x).lower())
        return w, [a + "_" + b for a, b in zip(w, w[1:])]
    def search(s, q, k=10, allow=None):
        w, b = s.split(q); terms = dict.fromkeys(w if s.mode == "words" else w + b)
        if not terms: return []
        sql, args = "SELECT rowid, -bm25(t) FROM t WHERE t MATCH ?", [" OR ".join(f'"{x}"' for x in terms)]
        if allow is not None:
            sql += f" AND key IN ({','.join('?' * len(allow))})"; args += list(allow)
        return s.db.execute(sql + " ORDER BY bm25(t), rowid LIMIT ?", args + [k]).fetchall()

def segments(x):  # như experiments/H2/ctxsuff.py
    out = []
    for part in str(x.get("source_excerpt") or "").split(" | "):
        out += [s.strip(" .;,") for s in re.split(r"\s*(?:\.\.\.|…)\s*", part)]
    return [s for s in out if len(s) >= 8]

def run(variant):
    import numpy as np
    F, tmp = load_code(); H, E, GP = F.H, F.E, F.GP
    for p in sorted(glob.glob(os.path.join(ROOT, "experiments", "**", "qemb_bge*.npz"), recursive=True)):
        with np.load(p) as z:
            for k in z.files: F._MEM.setdefault(k, z[k] / np.linalg.norm(z[k]))
    def offline(*a, **k): raise RuntimeError("thiếu vector câu hỏi trong cache")
    F.urllib.request.urlopen = offline
    F.QCACHE = os.path.join(tmp, "none.npz")
    W = F.world(); K = F.CONFIGS["S-J60"]
    if variant != "base":
        stexts = [n["lines"][0][:200] + "\n" + W.node_slices[id(n)][j] for _, n, j in W.slices]
        ctexts = [c["text"] for d in W.docs for c in d["chunks"]]
        assert len(ctexts) == len(W.idx.meta)
        W.idx = FTS(variant, ctexts, [m["key"] for m in W.idx.meta], W.idx.meta)
        W.sidx = FTS(variant, stexts, [k for k, _, _ in W.slices], W.sidx.meta)
    rows, t0 = [], time.time()
    for name in SETS:
        qs = [json.loads(l) for l in io.open(os.path.join(ROOT, "data", "eval", name + ".jsonl"), encoding="utf-8") if l.strip()]
        for x in qs:
            q = x["question"]; qv = F.qembed_bge([q])[q]
            F.set_cfg(K["ret"], 0); c = F.ctx(W, q, qv)
            gate = GP.gate(W, q, c["sel"], c["s1"])
            segs = [H.T.flat(s) for s in segments(x)]
            gold = {E.norm_num(r["doc_number"]) for r in x["expected_context_refs"]}
            def score(blocks):
                text = H.T.flat("\n".join(t for _, t in blocks))
                return bool(segs) and all(s in text for s in segs), sum(len(t) for _, t in blocks)
            s1ok, n1 = score(c["blocks"])
            rec = {"set": name, "id": x["id"], "answerable": bool(gold) and bool(segs), "gate": bool(gate), "sel": list(c["sel"]),
                   "docs_ok": bool(gold) and gold <= set(c["sel"]), "suff1": s1ok, "chars1": n1}
            try:
                b2, _ = F.p2_context(W, x, K, {q: qv}, 0); F.set_cfg(K["ret"], 0)
                rec["suff2"], rec["chars2"] = score(b2)
            except RuntimeError:
                F.set_cfg(K["ret"], 0); rec["suff2"] = None
            rows.append(rec)
    os.makedirs(RUNS, exist_ok=True)
    json.dump(rows, io.open(os.path.join(RUNS, variant + ".json"), "w", encoding="utf-8"), ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True)
    print(variant, len(rows), "câu,", round(time.time() - t0), "s, thiếu vector lượt 2:", sum(r["suff2"] is None for r in rows))

def report():
    R = {v: json.load(io.open(os.path.join(RUNS, v + ".json"), encoding="utf-8")) for v in VARIANTS if os.path.exists(os.path.join(RUNS, v + ".json"))}
    base = R["base"]
    both2 = [i for i in range(len(base)) if all(R[v][i]["suff2"] is not None for v in R)]
    ans = [i for i, r in enumerate(base) if r["answerable"]]; un = [i for i, r in enumerate(base) if not r["answerable"]]
    print(f"{len(base)} câu: {len(ans)} có đáp án, {len(un)} không có đáp án; lượt 2 so trên {sum(i in set(ans) for i in both2)} câu có đủ vector")
    a2 = [i for i in ans if i in set(both2)]
    for v, rows in R.items():
        def paired(key, idx):
            g = sum(rows[i][key] and not base[i][key] for i in idx); l = sum(base[i][key] and not rows[i][key] for i in idx)
            return f"{sum(bool(rows[i][key]) for i in idx)}/{len(idx)} (+{g} -{l})"
        n = g_ = 0
        print(f"{v:8s} đủ ngữ cảnh L1 {paired('suff1', ans)} | L2 {paired('suff2', a2)} | đủ văn bản {paired('docs_ok', ans)} | "
              f"chặn nhầm {sum(rows[i]['gate'] for i in ans)} | chặn đúng {sum(rows[i]['gate'] for i in un)}/{len(un)} | "
              f"văn bản chọn khác mốc {sum(rows[i]['sel'] != base[i]['sel'] for i in range(len(rows)))} | ký tự L1 TB {sum(r['chars1'] for r in rows) // len(rows)}")

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    run(sys.argv[2]) if sys.argv[1] == "run" else report()
