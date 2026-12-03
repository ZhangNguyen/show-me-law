"""Round-2 experiment (Agent D) on legal_benchmark_v2: catalog router + whole-document reading, no chunk retrieval.
Steps (each writes JSON into this folder so a crash never re-spends the free-request quota):
  python nav2.py route 1|5|10   -> batched LLM routing of questions without an in-corpus số hiệu over a catalog
                                   of 108 real docs (+ decoys to simulate a 5x/10x corpus)        -> route_{m}x.json
  python nav2.py answer         -> whole routed document(s) in context, questions batched per document pack -> answers.json
  python nav2.py probe          -> 2 questions run exactly as deployed (1 question per call) for latency -> probe.json
  python nav2.py score          -> pred_D.jsonl for scripts/eval/score.py + router accuracy + C's BM25 on same questions
Free model only (budget): nvidia/nemotron-3-ultra-550b-a55b:free.
"""
import sys, os, re, json, time, random, urllib.request, urllib.error, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nav  # parsed DOCS, BYKEY, key(), norm(), NUM (round-1 code)

MODEL = "nvidia/nemotron-3-ultra-550b-a55b:free"
V2 = r"C:\AI\LegalRAG\data\eval\legal_benchmark_v2.jsonl"
HERE = os.path.dirname(os.path.abspath(__file__))
P = lambda f: os.path.join(HERE, f)
QS = [json.loads(l) for l in open(V2, encoding="utf-8")]
GENERIC = re.compile(r"phạm vi|đối tượng|hiệu lực|trách nhiệm|tổ chức thực hiện|giải thích từ ngữ|như sau", re.I)
PROV = ["HÀ NỘI", "HỒ CHÍ MINH", "ĐỒNG THÁP", "QUẢNG TRỊ", "CẦN THƠ", "ĐÀ NẴNG", "HẢI PHÒNG", "HUẾ", "AN GIANG", "LÂM ĐỒNG",
        "GIA LAI", "ĐẮK LẮK", "KHÁNH HÒA", "NGHỆ AN", "THANH HÓA", "QUẢNG NINH", "LÀO CAI", "TÂY NINH", "VĨNH LONG", "CÀ MAU",
        "BẮC NINH", "PHÚ THỌ", "NINH BÌNH", "HƯNG YÊN", "THÁI NGUYÊN", "LẠNG SƠN", "SƠN LA", "HÀ TĨNH", "QUẢNG NGÃI", "ĐỒNG NAI"]

def entry(d):
    L = d["text"].split("\n"); i = next((j for j, l in enumerate(L[:15]) if l.startswith("Số:")), 0)
    m = re.search(r"ngày (\d+) tháng (\d+) năm (\d{4})", L[i + 1] if i + 1 < len(L) else "")
    date = f"{m.group(1)}/{m.group(2)}/{m.group(3)}" if m else ""
    title = []
    for l in L[i + 2:i + 6]:
        if l.startswith(("Căn cứ", "Theo đề nghị")) or (title and not l.isupper()): break
        title.append(l)
    heads = [re.sub(r"^Điều \d+[a-zđ]?\.\s*", "", n["head"])[:60] for n in d["nodes"][1:]
             if n["head"].startswith(("Điều", "I", "V", "X")) and not GENERIC.search(n["head"])]
    return {"key": d["so_hieu"], "date": date, "title": " ".join(title)[:300], "heads": "; ".join(heads)[:250]}

def line(e): return f'{e["key"]} | {e["date"]} | {e["title"]} | {e["heads"]}'

def catalog(mult, seed=7):
    """Real catalog + (mult-1) decoys per doc. Decoys are near-duplicates (harder than real growth):
    title with another province (same year), or same title with an older year and another số hiệu."""
    rnd = random.Random(seed); real = [entry(d) for d in nav.DOCS]; out = list(real); used = {nav.key(e["key"]) for e in real}
    for e in real:
        for _ in range(mult - 1):
            t, date = e["title"], e["date"]
            prov = [p for p in PROV if p in t.upper()]
            if prov:
                t = re.sub(prov[0], rnd.choice([p for p in PROV if p != prov[0]]), t, flags=re.I)
                yr = date[-4:] or "2026"
            else:
                yr = str(rnd.randint(2015, 2025)); date = re.sub(r"\d{4}$", yr, date) or f"1/1/{yr}"
            while True:
                k = re.sub(r"^\d+", str(rnd.randint(1, 3000)), e["key"])
                k = re.sub(r"/20\d\d/", f"/{yr}/", k)
                if nav.key(k) not in used: used.add(nav.key(k)); break
            out.append({"key": k, "date": date, "title": t, "heads": e["heads"]})
    rnd.shuffle(out)
    return out

def llm(prompt, max_tokens):
    body = json.dumps({"model": MODEL, "messages": [{"role": "user", "content": prompt}], "temperature": 0,
                       "max_tokens": max_tokens, "reasoning": {"effort": "low"}}).encode()  # round-1 run burnt 16k hidden reasoning tokens
    hdr = {"Authorization": "Bearer " + os.environ["OPENROUTER_API_KEY"], "Content-Type": "application/json"}
    for wait in (20, 60, 120, None):
        t = time.time()
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", body, hdr), timeout=900))
            if "choices" in r: break
            err = r.get("error")
        except urllib.error.HTTPError as e:
            err = f"{e.code} {e.read()[:300]!r}"
        if wait is None: raise RuntimeError(err)
        print("retry after", wait, "s:", err, flush=True); time.sleep(wait)
    txt = r["choices"][0]["message"].get("content") or ""
    m = re.search(r"\{.*\}", txt, re.S)
    try: js = json.loads(m.group(0)) if m else {}
    except Exception: js = {}
    u = r.get("usage", {})
    return js, {"s": round(time.time() - t, 1), "in": u.get("prompt_tokens", 0), "out": u.get("completion_tokens", 0),
                "reasoning": (u.get("completion_tokens_details") or {}).get("reasoning_tokens", 0), "raw_len": len(txt)}

def regex_docs(q): return list(dict.fromkeys(nav.BYKEY[nav.key(m)]["so_hieu"] for m in nav.NUM.findall(q) if nav.key(m) in nav.BYKEY))
TO_ROUTE = [q for q in QS if not regex_docs(q["question"])]

ROUTE_P = ("Danh mục văn bản trong kho (mỗi dòng: số hiệu | ngày ban hành | tên văn bản | một số Điều/mục chính).\n{cat}\n\n"
           "Với MỖI câu hỏi dưới đây, chọn tối đa 2 số hiệu văn bản nhiều khả năng chứa câu trả lời, xếp theo độ phù hợp. "
           "Nếu nhiều văn bản cùng tên, ưu tiên văn bản ban hành gần nhất và đúng địa phương được hỏi.\n{qs}\n\n"
           'Chỉ trả JSON: {{"<id>": ["<số hiệu>", "..."], ...}} cho tất cả id.')

def route(mult):
    cat = catalog(mult)
    qs = "\n".join(f'[{q["id"]}] {q["question"]}' for q in TO_ROUTE)
    js, c = llm(ROUTE_P.format(cat="\n".join(line(e) for e in cat), qs=qs), 32000)
    json.dump({"mult": mult, "catalog_entries": len(cat), "catalog_chars": sum(len(line(e)) + 1 for e in cat), "usage": c, "routes": js},
              open(P(f"route_{mult}x.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(mult, len(cat), c)

ANS_P = ("Bạn là trợ lý pháp lý. Chỉ dựa vào các văn bản dưới đây, trả lời từng câu hỏi bằng tiếng Việt, ngắn gọn, đủ ý. "
         "Mỗi câu hỏi ghi rõ văn bản cần đọc. Với văn bản hợp nhất/sửa đổi, dùng quy định hiện hành và nêu văn bản sửa đổi nếu có.\n\n{docs}\n\n"
         "CÂU HỎI:\n{qs}\n\nChỉ trả JSON: {{\"<id>\": {{\"answer\": \"...\", \"citations\": [{{\"so_hieu\": \"...\", \"dieu\": \"Điều N\", \"khoan\": \"Khoản N hoặc rỗng\"}}], "
         "\"quote\": \"một câu trích NGUYÊN VĂN làm căn cứ\"}}, ...}} cho tất cả id.")

def routed(q, r1):
    return regex_docs(q["question"]) or [k for k in r1.get(q["id"], []) if nav.key(k) in nav.BYKEY][:2]

def answer(budget=170_000):
    r1 = json.load(open(P("route_1x.json"), encoding="utf-8"))["routes"]
    out = json.load(open(P("answers.json"), encoding="utf-8")) if os.path.exists(P("answers.json")) else {"packs": []}
    done = {i for p in out["packs"] for i in p["ids"]}
    need = {q["id"]: [nav.BYKEY[nav.key(k)]["so_hieu"] for k in routed(q, r1)] for q in QS if q["id"] not in done}
    packs = []  # greedy first-fit: a pack = set of docs (<= budget chars) + questions whose docs are all inside
    for qid, ds in sorted(need.items(), key=lambda x: -sum(len(nav.BYKEY[nav.key(d)]["text"]) for d in x[1])):
        size = lambda s: sum(len(nav.BYKEY[nav.key(d)]["text"]) for d in s)
        p = next((p for p in packs if size(p["docs"] | set(ds)) <= budget), None)
        if p is None: p = {"docs": set(), "ids": []}; packs.append(p)
        p["docs"] |= set(ds); p["ids"].append(qid)
    Q = {q["id"]: q for q in QS}
    for p in packs:
        docs = "\n\n".join(f'=== VĂN BẢN {d} ===\n{nav.BYKEY[nav.key(d)]["text"]}' for d in sorted(p["docs"]))
        qs = "\n".join(f'[{i}] (đọc văn bản: {", ".join(need[i]) or "không xác định"}) {Q[i]["question"]}' for i in p["ids"])
        js, c = llm(ANS_P.format(docs=docs, qs=qs), 40000)
        out["packs"].append({"docs": sorted(p["docs"]), "ids": p["ids"], "chars": len(docs), "usage": c, "answers": js})
        json.dump(out, open(P("answers.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(len(p["ids"]), "q", len(docs), "chars", c, "parsed", len(js), flush=True)

def probe():
    """Deployed path, one question per call: router (1x catalog) -> answer over its routed doc(s)."""
    cat = "\n".join(line(entry(d)) for d in nav.DOCS); Q = {q["id"]: q for q in QS}; res = []
    for qid in ("nodoc_007", "nodoc_017"):
        q = Q[qid]; t = time.time()
        r, c1 = llm(ROUTE_P.format(cat=cat, qs=f'[{qid}] {q["question"]}'), 8000)
        ds = routed(q, r)
        docs = "\n\n".join(f'=== VĂN BẢN {d} ===\n{nav.BYKEY[nav.key(d)]["text"]}' for d in ds)
        a, c2 = llm(ANS_P.format(docs=docs, qs=f'[{qid}] (đọc văn bản: {", ".join(ds)}) {q["question"]}'), 16000)
        res.append({"id": qid, "docs": ds, "doc_chars": len(docs), "router": c1, "answer": c2, "wall_s": round(time.time() - t, 1), "out": a})
        print(res[-1]["id"], ds, res[-1]["wall_s"], c1, c2, flush=True)
    json.dump(res, open(P("probe.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

def score():
    Q = {q["id"]: q for q in QS}
    gold = lambda q: {nav.key(r["doc_number"]) for r in q["expected_context_refs"]}
    rep = {}
    for m in (1, 5, 10):
        if not os.path.exists(P(f"route_{m}x.json")): continue
        R = json.load(open(P(f"route_{m}x.json"), encoding="utf-8")); rt = R["routes"]
        t1 = sum(1 for q in TO_ROUTE if [nav.key(k) for k in rt.get(q["id"], [])][:1] and nav.key(rt[q["id"]][0]) in gold(q))
        t2 = sum(1 for q in TO_ROUTE if gold(q) & {nav.key(k) for k in rt.get(q["id"], [])[:2]})
        by = {}
        for q in TO_ROUTE:
            c = by.setdefault(q["category"], [0, 0]); c[1] += 1
            c[0] += bool([nav.key(k) for k in rt.get(q["id"], [])][:1] and nav.key(rt[q["id"]][0]) in gold(q))
        rep[f"router_{m}x"] = {"entries": R["catalog_entries"], "catalog_chars": R["catalog_chars"], "n": len(TO_ROUTE),
                               "top1": t1, "top2": t2, "top1_by_cat": by, "usage": R["usage"]}
    A = json.load(open(P("answers.json"), encoding="utf-8")); r1 = json.load(open(P("route_1x.json"), encoding="utf-8"))["routes"]
    ans = {i: a for p in A["packs"] for i, a in (p["answers"] or {}).items()}
    pred, qv = [], 0
    for q in QS:
        a = ans.get(q["id"]) or {}; cits = a.get("citations") or []
        cited = [{"doc_number": c.get("so_hieu", ""), "article": c.get("dieu") or "", "clause": c.get("khoan") or ""} for c in cits]
        ds = routed(q, r1)
        pred.append({"id": q["id"], "answer": a.get("answer", ""), "cited_refs": cited,
                     "retrieved_refs": cited + [{"doc_number": d, "article": "", "clause": ""} for d in ds]})
        quote = nav.norm(a.get("quote") or "")
        qv += bool(quote) and quote[:80] in nav.norm("\n".join(nav.BYKEY[nav.key(d)]["text"] for d in ds if nav.key(d) in nav.BYKEY))
    open(P("pred_D.jsonl"), "w", encoding="utf-8").write("\n".join(json.dumps(p, ensure_ascii=False) for p in pred))
    rep["answered"] = sum(1 for q in QS if q["id"] in ans); rep["quote_verbatim"] = qv
    rep["answer_usage"] = {"calls": len(A["packs"]), "in": sum(p["usage"]["in"] for p in A["packs"]),
                           "out": sum(p["usage"]["out"] for p in A["packs"]), "s": [p["usage"]["s"] for p in A["packs"]]}
    rep["score_py_D"] = json.loads(subprocess.run([sys.executable, r"C:\AI\LegalRAG\scripts\eval\score.py", "--gold", V2, "--pred", P("pred_D.jsonl"), "--json"],
                                                  capture_output=True, text=True, encoding="utf-8").stdout)
    # C's own BM25 (experiments/C/exp1_bm25.py, imported read-only) on the same v2 questions, no LLM
    sys.path.insert(0, r"C:\AI\LegalRAG\experiments\C"); import exp1_bm25 as C
    import glob
    docs = [C.parse_doc(os.path.basename(f), C.extract(f)) for f in sorted(glob.glob(C.RAW + r"\*.docx"))]
    idx = C.BM25(); allk = {d["key"] for d in docs}; so = {d["key"]: d["so_hieu"] for d in docs}
    for d in docs:
        for c in d["chunks"]: idx.add(c["text"], {"key": d["key"], "dieu": c["dieu"]})
    bp = []
    for q in QS:
        found = {C.norm_num(m.group(0)) for m in C.NUM_RE.finditer(q["question"])} & allk
        top = idx.search(q["question"], 10, found or None)
        refs = [{"doc_number": so[idx.meta[i]["key"]], "article": idx.meta[i]["dieu"] or "", "clause": ""} for i, _ in top]
        bp.append({"id": q["id"], "cited_refs": refs[:1], "retrieved_refs": refs})
    open(P("pred_C_bm25.jsonl"), "w", encoding="utf-8").write("\n".join(json.dumps(p, ensure_ascii=False) for p in bp))
    rep["score_py_C_bm25"] = json.loads(subprocess.run([sys.executable, r"C:\AI\LegalRAG\scripts\eval\score.py", "--gold", V2, "--pred", P("pred_C_bm25.jsonl"), "--json"],
                                                       capture_output=True, text=True, encoding="utf-8").stdout)
    json.dump(rep, open(P("round2_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(rep, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "route": route(int(sys.argv[2]))
    elif cmd == "answer": answer()
    elif cmd == "probe": probe()
    elif cmd == "score": score()
    elif cmd == "show":  # offline self-check, no API
        for m in (1, 5, 10): c = catalog(m); print(m, len(c), sum(len(line(e)) + 1 for e in c), "chars")
        print("\n".join(line(e) for e in catalog(1)[:3])); print("to_route", len(TO_ROUTE))
        print("decoys:", "\n".join(line(e) for e in catalog(5) if "ĐỒNG THÁP" in e["title"].upper() or "KHIẾU NẠI" in e["title"])[:1500])
