r"""Round-1 experiment (Agent C): structure-aware chunking + pure-python BM25 + doc-number router.
No API calls, no deps. Measures doc/article hit@k on legal_benchmark_25, build + query latency.
Run: python -I C:\AI\LegalRAG\experiments\C\exp1_bm25.py
"""
import sys, re, json, math, time, glob, os, unicodedata, statistics
from collections import Counter, defaultdict
sys.path.insert(0, r"C:\AI\LegalRAG\scripts\eval")
from extract import extract  # reuse shared docx->text (read-only)

RAW = r"C:\AI\LegalRAG\data\raw"
EVAL = r"C:\AI\LegalRAG\data\eval\legal_benchmark_25.jsonl"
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

def toks(s):
    w = re.findall(r"\w+", unicodedata.normalize("NFC", s).lower())
    return w + [a + "_" + b for a, b in zip(w, w[1:])]  # syllable bigrams ~ Vietnamese compound words

class BM25:
    def __init__(s, k1=1.2, b=0.75): s.k1, s.b, s.post, s.dl, s.meta = k1, b, defaultdict(list), [], []
    def add(s, text, meta):  # incremental: O(len(chunk)); idf computed at query time
        i = len(s.dl); tf = Counter(toks(text)); s.dl.append(sum(tf.values())); s.meta.append(meta)
        for t, c in tf.items(): s.post[t].append((i, c))
    def search(s, q, k=10, allow=None):
        N, avg = len(s.dl), sum(s.dl) / len(s.dl); sc = defaultdict(float)
        for t in set(toks(q)):
            p = s.post.get(t)
            if not p: continue
            idf = math.log(1 + (N - len(p) + .5) / (len(p) + .5))
            for i, c in p:
                if allow is not None and s.meta[i]["key"] not in allow: continue
                sc[i] += idf * c * (s.k1 + 1) / (c + s.k1 * (1 - s.b + s.b * s.dl[i] / avg))
        return sorted(sc.items(), key=lambda x: -x[1])[:k]

def main():
    t0 = time.perf_counter()
    docs = [parse_doc(os.path.basename(f), extract(f)) for f in sorted(glob.glob(RAW + r"\*.docx"))]
    t_parse = time.perf_counter() - t0
    t0 = time.perf_counter(); idx = BM25(); per_doc = []
    for d in docs:
        a = time.perf_counter()
        for c in d["chunks"]: idx.add(c["text"], {"key": d["key"], "dieu": c["dieu"], "file": d["file"]})
        per_doc.append(time.perf_counter() - a)
    t_index = time.perf_counter() - t0
    keys = Counter(d["key"] for d in docs)
    stats = {"docs": len(docs), "chunks": len(idx.dl), "missing_so_hieu": [d["file"] for d in docs if not d["key"]],
             "dup_so_hieu": [k for k, v in keys.items() if v > 1], "parse_s": round(t_parse, 2),
             "index_s": round(t_index, 2), "per_doc_index_ms_max": round(max(per_doc) * 1000, 1),
             "chunk_chars_median": statistics.median(len(c["text"]) for d in docs for c in d["chunks"]),
             "chunk_chars_p95": sorted(len(c["text"]) for d in docs for c in d["chunks"])[int(.95 * len(idx.dl))]}
    allkeys = set(keys)
    qs = [json.loads(l) for l in open(EVAL, encoding="utf-8")]
    res, lat = {}, []
    for variant in ["A_full_q_bm25", "A_full_q_router+bm25", "B_no_number_bm25"]:
        hits = {k: [0, 0] for k in (1, 3, 5, 10)}; n_art = 0; per_q = []
        for q in qs:
            text = q["question"]
            if variant.startswith("B"):
                text = NUM_RE.sub(" ", text)
            allow = None
            if "router" in variant:
                found = {norm_num(m.group(0)) for m in NUM_RE.finditer(text)} & allkeys
                allow = found or None
            a = time.perf_counter(); top = idx.search(text, 10, allow); lat.append(time.perf_counter() - a)
            exp = q["expected_context_refs"][0]; ek = norm_num(exp["doc_number"]); ea = exp["article"]
            has_art = bool(ea); n_art += has_art
            rank_doc = next((r for r, (i, _) in enumerate(top) if idx.meta[i]["key"] == ek), None)
            rank_art = next((r for r, (i, _) in enumerate(top) if idx.meta[i]["key"] == ek and idx.meta[i]["dieu"] == ea), None)
            for k in hits:
                hits[k][0] += rank_doc is not None and rank_doc < k
                hits[k][1] += has_art and rank_art is not None and rank_art < k
            per_q.append((q["id"], rank_doc, rank_art if has_art else "n/a"))
        res[variant] = {"doc_hit@k": {k: f"{v[0]}/{len(qs)}" for k, v in hits.items()},
                        "article_hit@k": {k: f"{v[1]}/{n_art}" for k, v in hits.items()}, "per_q(doc_rank,art_rank)": per_q}
    lat.sort()
    stats["query_ms_p50"] = round(lat[len(lat) // 2] * 1000, 2); stats["query_ms_p95"] = round(lat[int(.95 * len(lat))] * 1000, 2)
    out = {"stats": stats, "results": res}
    json.dump(out, open(r"C:\AI\LegalRAG\experiments\C\exp1_results.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"stats": stats, **{k: {kk: vv for kk, vv in v.items() if kk != "per_q(doc_rank,art_rank)"} for k, v in res.items()}}, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
