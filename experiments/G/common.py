r"""Agent G (debate 2) shared helpers. Copied (not imported) from experiments/C so C's folder is never touched.
Chunking is byte-identical to C's exp1_bm25.parse_doc + exp3_v2.build so the cached corpus embeddings
experiments/C/emb_qwen3_8b.npy (read-only) stay aligned. Query embeddings are cached in G/qemb_*.npy.
Run scripts with: set PYTHONDONTWRITEBYTECODE=1 & C:\AI\LegalRAG\experiments\C\.venv\Scripts\python.exe <script>
"""
import os, re, sys, json, glob, math, time, unicodedata, urllib.request
from collections import Counter, defaultdict
import numpy as np
sys.path.insert(0, r"C:\AI\LegalRAG\scripts\eval")
from extract import extract  # shared read-only helper
import score as S            # shared read-only scorer

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = r"C:\AI\LegalRAG\data\raw"
V2 = r"C:\AI\LegalRAG\data\eval\legal_benchmark_v2.jsonl"
CX = r"C:\AI\LegalRAG\data\eval\legal_benchmark_complex.jsonl"
EMB = r"C:\AI\LegalRAG\experiments\C\emb_qwen3_8b.npy"
CYR = str.maketrans("САВЕНКМОРТХсаеорх", "CABEHKMOPTXcaeopx")
NUM_RE = re.compile(r"(\d+)\s*/\s*(?:(\d{4})\s*/\s*)?([A-ZĐa-zđСТ]+(?:\s*-\s*[A-ZĐa-zđ0-9СТ]+)+)")
DIEU_RE = re.compile(r"^Điều\s+(\d+[a-zđ]?)\.?\s*(.*)")
ROMAN_RE = re.compile(r"^([IVX]+)\.\s+(.*)")
KHOAN_RE = re.compile(r"^\d+\.\s")
EFFECT_RE = re.compile(r"hiệu lực|thi hành|chuyển tiếp|bãi bỏ|thay thế", re.I)

def norm_num(s):
    s = unicodedata.normalize("NFC", s).translate(CYR).upper().replace("Đ", "D")
    return re.sub(r"\s+", "", s)

def norm(s): return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s.replace("\xa0", " "))).strip()

def parse_doc(fname, text):  # == C exp1_bm25.parse_doc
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
    return w + [a + "_" + b for a, b in zip(w, w[1:])]

class BM25:
    def __init__(s, k1=1.2, b=0.75): s.k1, s.b, s.post, s.dl = k1, b, defaultdict(list), []
    def add(s, text):
        i = len(s.dl); tf = Counter(toks(text)); s.dl.append(sum(tf.values()))
        for t, c in tf.items(): s.post[t].append((i, c))
    def scores(s, q):
        N, avg = len(s.dl), sum(s.dl) / len(s.dl); sc = np.zeros(N, dtype=np.float32)
        for t in set(toks(q)):
            p = s.post.get(t)
            if not p: continue
            idf = math.log(1 + (N - len(p) + .5) / (len(p) + .5))
            for i, c in p: sc[i] += idf * c * (s.k1 + 1) / (c + s.k1 * (1 - s.b + s.b * s.dl[i] / avg))
        return sc

class Corpus:
    """chunks with meta; units = (doc_key, 'Điều N' or '#ci'); same order as C's embedding cache."""
    def __init__(self):
        t0 = time.perf_counter()
        self.files = sorted(glob.glob(RAW + r"\*.docx"))
        self.full = {}; self.docs = []
        for f in self.files:
            t = extract(f); d = parse_doc(os.path.basename(f), t); self.docs.append(d); self.full[d["key"]] = t
        self.parse_s = time.perf_counter() - t0
        self.dk = {d["key"]: d for d in self.docs}
        self.meta, self.texts, self.bm = [], [], BM25()
        for d in self.docs:
            for ci, c in enumerate(d["chunks"]):
                title = c["text"].split("\n", 1)[0].split(" | ", 1)[-1]
                self.meta.append({"key": d["key"], "dieu": c["dieu"] or "", "ci": ci,
                                  "effect": bool(c["dieu"] and EFFECT_RE.search(title))})
                self.texts.append(c["text"][:6000]); self.bm.add(c["text"])
        self.M = np.load(EMB); assert len(self.M) == len(self.texts), (len(self.M), len(self.texts))
        self.unit_of = [self.uid(m) for m in self.meta]
        self.by_unit = defaultdict(list)
        for i, u in enumerate(self.unit_of): self.by_unit[u].append(i)
        self.by_doc = defaultdict(list)
        for i, m in enumerate(self.meta): self.by_doc[m["key"]].append(i)
        self.keyset = set(self.dk)
        # short key (no year) -> key, for resolving "Quyết định số 18/2026/QĐ-UBND" mentions inside docs
        self.short = {S.norm_doc(d["so_hieu"]): d["key"] for d in self.docs}
        # VBHN footnote lines "[n] ..." per doc
        self.fn = {k: {m.group(1): l for l in t.split("\n") for m in [re.match(r"^\[(\d+)\]", l)] if m} for k, t in self.full.items()}

    def uid(self, m): return (m["key"], m["dieu"] or f"#{m['ci']}")
    def body(self, i): return self.texts[i].split("\n", 1)[-1]
    def ref(self, u, clause=""):
        return {"doc_number": self.dk[u[0]]["so_hieu"], "article": "" if u[1].startswith("#") else u[1], "clause": clause}

# ---------------- query embeddings (OpenRouter, cached) ----------------
COST = {"embed": 0.0}
def _post(path, body):
    req = urllib.request.Request("https://openrouter.ai/api/v1/" + path, json.dumps(body).encode("utf-8"),
                                 {"Authorization": "Bearer " + os.environ["OPENROUTER_API_KEY"], "Content-Type": "application/json"})
    for a in range(4):
        try: return json.load(urllib.request.urlopen(req, timeout=60))
        except Exception:
            if a == 3: raise
            time.sleep(2 ** a)

def embed(texts, model="qwen/qwen3-embedding-8b"):
    r = _post("embeddings", {"model": model, "input": texts})
    COST["embed"] += float(r.get("usage", {}).get("cost", 0) or 0)
    v = np.array([d["embedding"] for d in sorted(r["data"], key=lambda d: d["index"])], dtype=np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)

def qemb(name, questions):
    p = os.path.join(HERE, f"qemb_{name}.npy")
    if os.path.exists(p):
        Q = np.load(p)
        if len(Q) == len(questions): return Q
    Q = np.vstack([embed(questions[i:i + 32]) for i in range(0, len(questions), 32)]); np.save(p, Q)
    return Q

def load(path): return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]

def split_complex(qs):
    """dev/holdout: within each category (ids sorted), even position -> dev, odd -> holdout. Fixed before any run."""
    by = defaultdict(list)
    for q in qs: by[q["category"]].append(q["id"])
    dev = {i for ids in by.values() for j, i in enumerate(sorted(ids)) if j % 2 == 0}
    return {q["id"]: ("dev" if q["id"] in dev else "holdout") for q in qs}
