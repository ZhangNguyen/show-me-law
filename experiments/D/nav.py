"""Round-1 experiment (Agent D): no-chunk-retrieval QA over data/raw.
Variants: toc  = catalog/regex -> LLM reads document ToC, picks nodes -> LLM reads nodes, answers (2 calls)
          tocl = toc but each ToC line also shows 140 chars of lead text
          full = catalog/regex -> LLM reads WHOLE document, answers (1 call, CAG-style)
Usage: python nav.py <variant> <model> [limit]   -> writes out_<variant>_<model>.jsonl + prints summary
"""
import sys, os, re, json, time, unicodedata, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, r"C:\AI\LegalRAG\scripts\eval")
from extract import load_all  # read-only reuse of the shared docx extractor

EVAL = r"C:\AI\LegalRAG\data\eval\legal_benchmark_25.jsonl"
OUT = os.path.dirname(os.path.abspath(__file__))
CYR = str.maketrans("САВЕНКМОРТХ", "CABEHKMOPTX")

def key(s):  # canonical số hiệu: 10/2026/NQ-CP == 10/2026/NQ- CP == 10/2026/nq-cp ; Đ->D
    s = unicodedata.normalize("NFC", s).translate(CYR).upper().replace("Đ", "D")
    return re.sub(r"\s+", "", s)

def norm(s): return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s).lower()).strip(" .…")

HEAD = re.compile(r"^(Điều \d+[a-zđ]?\.|[IVX]+\.\s|(Chương|CHƯƠNG) [IVXLC]+\b|(Mục|MỤC) \d+|PHỤ LỤC|Phụ lục\b)")
SUB = re.compile(r"^\d+(\.\d+)*\.\s")

def parse(name, text):
    lines = text.split("\n")
    sh = next((l[3:].strip() for l in lines[:15] if l.startswith("Số:")), name)
    i = next((k for k, l in enumerate(lines[:15]) if l.startswith("Số:")), 0)
    title = " ".join(lines[i + 2:i + 5])[:260]
    nodes, cur = [], {"id": "n0", "head": "(phần đầu: tiêu đề, căn cứ)", "lines": []}
    for l in lines:
        if HEAD.match(l):
            nodes.append(cur); cur = {"id": f"n{len(nodes)}", "head": l[:110], "lines": []}
        cur["lines"].append(l)
    nodes.append(cur)
    for n in nodes:
        subs = [l[:70] for l in n["lines"][1:] if SUB.match(l) and len(l) < 100][:8]
        n["toc"] = f'{n["id"]} | {n["head"]}' + (" | " + "; ".join(subs) if subs else "")
        n["text"] = "\n".join(n["lines"])
        body = " ".join(n["lines"][1:])[:140]
        n["tocl"] = n["toc"] + (" :: " + body if body else "")  # ToC + lead text (variant tocl)
    return {"name": name, "so_hieu": sh, "key": key(sh), "title": title, "text": text, "nodes": nodes}

DOCS = [parse(k, v) for k, v in load_all().items()]
BYKEY = {d["key"]: d for d in DOCS}
NUM = re.compile(r"\d+(?:/\d{4})?/[A-ZĐa-zđ]+-[A-ZĐa-zđ0-9]+")

def llm(model, prompt, max_tokens=1500):  # roomy: some models spend tokens on hidden reasoning
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0,
                       "max_tokens": max_tokens, "usage": {"include": True}}).encode()
    req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", body,
                                 {"Authorization": "Bearer " + os.environ["OPENROUTER_API_KEY"], "Content-Type": "application/json"})
    t = time.time()
    for attempt in range(3):
        try:
            r = json.load(urllib.request.urlopen(req, timeout=120)); break
        except Exception as e:
            if attempt == 2: raise
            time.sleep(3)
    txt = r["choices"][0]["message"]["content"] or ""
    m = re.search(r"\{.*\}", txt, re.S)
    try: js = json.loads(m.group(0)) if m else {}
    except Exception: js = {}
    u = r.get("usage", {})
    return js, {"s": round(time.time() - t, 2), "in": u.get("prompt_tokens", 0), "out": u.get("completion_tokens", 0),
                "cached": (u.get("prompt_tokens_details") or {}).get("cached_tokens", 0), "cost": u.get("cost", 0) or 0}

def resolve(q, model, calls):
    hits = [BYKEY[key(m)] for m in NUM.findall(q) if key(m) in BYKEY]
    if hits: return hits[:2]
    cat = "\n".join(f'{d["key"]} | {d["title"][:200]}' for d in DOCS)
    js, c = llm(model, f"Danh mục văn bản (số hiệu | tên):\n{cat}\n\nCâu hỏi: {q}\nChọn tối đa 2 văn bản chứa câu trả lời. "
                       'Trả JSON {"docs":["<số hiệu>"]}.', 600); calls.append(("catalog", c))
    return [BYKEY[key(k)] for k in js.get("docs", []) if key(k) in BYKEY][:2]

ANS = ('Chỉ dựa vào văn bản dưới đây, trả lời câu hỏi bằng tiếng Việt, ngắn gọn, đầy đủ ý. Trả JSON '
       '{"answer":"...","citations":[{"so_hieu":"...","dieu":"Điều N hoặc rỗng","khoan":"Khoản N hoặc rỗng","muc":"tiêu đề mục nếu không có Điều"}],'
       '"quote":"một câu trích NGUYÊN VĂN từ văn bản làm căn cứ"}')

def run(q, variant, model):
    calls = []
    docs = resolve(q["question"], model, calls)
    if variant == "full":
        ctx = "\n\n".join(f'=== {d["so_hieu"]} ===\n{d["text"]}' for d in docs)
    else:
        toc = "\n\n".join(f'=== {d["so_hieu"]} | {d["title"]} ===\n' + "\n".join(n["tocl" if variant == "tocl" else "toc"] for n in d["nodes"]) for d in docs)
        js, c = llm(model, f"Câu hỏi: {q['question']}\n\nMục lục:\n{toc}\n\nChọn tối đa 4 node cần đọc để trả lời (ưu tiên node cụ thể). "
                           'Trả JSON {"nodes":["<số hiệu>#nX"]}.', 600); calls.append(("toc", c))
        pick = []
        for s in js.get("nodes", []):
            sh, _, nid = s.rpartition("#")
            d = BYKEY.get(key(sh)) or (docs[0] if docs else None)
            n = next((n for n in d["nodes"] if n["id"] == nid), None) if d else None
            if n: pick.append(f'=== {d["so_hieu"]} > {n["head"]} ===\n{n["text"]}')
        ctx = "\n\n".join(pick)
    js, c = llm(model, f"{ANS}\n\nVĂN BẢN:\n{ctx}\n\nCÂU HỎI: {q['question']}"); calls.append(("answer", c))
    return docs, ctx, js, calls

def score(q, docs, ctx, js):
    exp = q["expected_context_refs"]
    cits = js.get("citations") or []
    doc_hit = all(key(r["doc_number"]) in {d["key"] for d in docs} for r in exp)
    ex = norm(max(re.split(r"\.\.\.|…", q["source_excerpt"]), key=len))[:50]  # excerpts elide with "..."
    ev_hit = ex in norm(ctx)
    def dnum(s): m = re.search(r"\d+[a-zđ]?", s or ""); return m.group(0) if m else None
    arts = [r for r in exp if r["article"]]
    cite_hit = None if not arts else all(any(key(c.get("so_hieu", "")) == key(r["doc_number"]) and dnum(c.get("dieu")) == dnum(r["article"]) for c in cits) for r in arts)
    quote = norm(js.get("quote") or "")
    alltext = norm("\n".join(d["text"] for d in docs))
    return {"doc_hit": doc_hit, "evidence_in_ctx": ev_hit, "cite_article_hit": cite_hit,
            "quote_verbatim": bool(quote) and quote[:80] in alltext}

def judge(q, js, model):
    j, c = llm(model, f"Câu hỏi: {q['question']}\nĐáp án chuẩn: {q['ground_truth']}\nCâu trả lời: {js.get('answer','')}\n"
                      'Câu trả lời có đúng và đủ ý chính so với đáp án chuẩn? Trả JSON {"score": 1 | 0.5 | 0}.', 300)
    return j.get("score"), c

def one(q, variant, model):
    t = time.time(); docs, ctx, js, calls = run(q, variant, model); wall = round(time.time() - t, 2)
    s = score(q, docs, ctx, js); jscore, jc = judge(q, js, model)
    return {"id": q["id"], "variant": variant, "model": model, "wall_s": wall, "ctx_chars": len(ctx), **s, "judge": jscore,
            "calls": calls, "judge_cost": jc["cost"], "docs": [d["so_hieu"] for d in docs], "out": js}

if __name__ == "__main__":
    variant, model = sys.argv[1], sys.argv[2]
    qs = [json.loads(l) for l in open(EVAL, encoding="utf-8")][: int(sys.argv[3]) if len(sys.argv) > 3 else None]
    with ThreadPoolExecutor(5) as ex: res = list(ex.map(lambda q: one(q, variant, model), qs))
    fn = os.path.join(OUT, f"out_{variant}_{model.replace('/', '_')}.jsonl")
    open(fn, "w", encoding="utf-8").write("\n".join(json.dumps(r, ensure_ascii=False) for r in res))
    n = len(res); avg = lambda k: round(sum(1 for r in res if r[k]) / n, 3)
    ca = [r for r in res if r["cite_article_hit"] is not None]
    walls = sorted(r["wall_s"] for r in res)
    cost = sum(c["cost"] for r in res for _, c in r["calls"]); jcost = sum(r["judge_cost"] for r in res)
    print(json.dumps({"variant": variant, "model": model, "n": n, "doc_hit": avg("doc_hit"), "evidence_in_ctx": avg("evidence_in_ctx"),
        "cite_article_hit": f'{sum(r["cite_article_hit"] for r in ca)}/{len(ca)}', "quote_verbatim": avg("quote_verbatim"),
        "judge_mean": round(sum(float(r["judge"] or 0) for r in res) / n, 3),
        "wall_p50": walls[n // 2], "wall_max": walls[-1], "avg_in_tokens": round(sum(c["in"] for r in res for _, c in r["calls"]) / n),
        "pipeline_cost_usd": round(cost, 5), "judge_cost_usd": round(jcost, 5)}, ensure_ascii=False))
