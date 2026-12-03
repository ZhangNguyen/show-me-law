r"""Round-2 experiment (Agent C): end-to-end structure-aware hybrid retrieval on legal_benchmark_v2 (68 q).
Retrieval variants (no LLM): bm25, dense, hybrid (RRF), hybrid+router+validity-prior ("C2").
Citation: (a) extractive, no LLM: top-1 Điều + best-overlap Khoản; (b) LLM nemotron-3-ultra:free reads top-6 Điều,
batched 6 questions/call to fit the shared free-model daily quota (50 req/day).
Outputs exp3_pred_<variant>.jsonl in score.py format.
Run: C:\AI\LegalRAG\experiments\C\.venv\Scripts\python.exe C:\AI\LegalRAG\experiments\C\exp3_v2.py [retrieval|llm]
"""
import os, sys, re, json, time, glob, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exp1_bm25 as E
import exp2_hybrid as H

HERE = os.path.dirname(os.path.abspath(__file__))
V2 = r"C:\AI\LegalRAG\data\eval\legal_benchmark_v2.jsonl"
GEN_MODEL = "nvidia/nemotron-3-ultra-550b-a55b:free"
VALID_RE = re.compile(r"hiệu lực|thay thế|bãi bỏ|sửa đổi|hợp nhất|chuyển tiếp|áp dụng .{0,30}đến khi", re.I)
EFFECT_RE = re.compile(r"hiệu lực|thi hành|chuyển tiếp|bãi bỏ|thay thế", re.I)

def build():
    docs = [E.parse_doc(os.path.basename(f), E.extract(f)) for f in sorted(glob.glob(E.RAW + r"\*.docx"))]
    idx = E.BM25(); texts = []
    for d in docs:
        for ci, c in enumerate(d["chunks"]):
            title = c["text"].split("\n", 1)[0].split(" | ", 1)[-1]
            idx.add(c["text"], {"key": d["key"], "so_hieu": d["so_hieu"], "dieu": c["dieu"] or "", "ci": ci,
                                "effect": ci == 0 or bool(c["dieu"] and EFFECT_RE.search(title))})
            texts.append(c["text"][:6000])
    M = np.load(r"C:\AI\LegalRAG\experiments\C\emb_qwen3_8b.npy"); assert len(M) == len(texts)  # F: read-only use of C's cache
    return docs, idx, texts, M

def unit(meta):  # retrieval unit = (doc, Điều); un-numbered sections are their own unit
    return (meta["key"], meta["dieu"] or f"#{meta['ci']}")

def retrieve(q, qv, idx, M, variant, allkeys):
    allow = None
    if variant in ("C2", "denseR"):
        found = {E.norm_num(m.group(0)) for m in E.NUM_RE.finditer(q)} & allkeys
        allow = found or None
    bm = [i for i, _ in idx.search(q, 50, allow)]
    sims = M @ qv
    if allow:
        sims = np.where(np.array([m["key"] in allow for m in idx.meta]), sims, -1)
    dn = [int(i) for i in np.argsort(-sims)[:50]]
    if variant == "bm25": ranked = bm
    elif variant in ("dense", "denseR"): ranked = dn
    else:
        s = {}
        for lst in (bm, dn):
            for r, i in enumerate(lst): s[i] = s.get(i, 0) + 1 / (60 + r)
        ranked = sorted(s, key=lambda i: -s[i])
    if variant == "C2" and VALID_RE.search(q):
        # structural prior: validity info lives in the header (VBHN amended-by list) and "Hiệu lực/thi hành" articles
        topdocs = list(dict.fromkeys(idx.meta[i]["key"] for i in ranked[:10]))[:2]
        eff = [i for i, m in enumerate(idx.meta) if m["key"] in topdocs and m["effect"]]
        ranked = ranked[:1] + [i for i in eff if i not in ranked[:1]] + [i for i in ranked[1:] if i not in eff]
    units, chunks_by_unit = [], {}
    for i in ranked:
        u = unit(idx.meta[i])
        if u not in chunks_by_unit: units.append(u); chunks_by_unit[u] = []
        chunks_by_unit[u].append(i)
    return units, chunks_by_unit

def ref(idx, u, docs_by_key, clause=""):
    return {"doc_number": docs_by_key[u[0]]["so_hieu"], "article": "" if u[1].startswith("#") else u[1], "clause": clause}

def best_clause(q, text, idx):
    """Extractive: pick the Khoản ('N. ...' line block) with the highest idf-weighted overlap with the question."""
    qt = set(E.toks(q)); N = len(idx.dl); best, bs = "", 0.0
    for m in re.finditer(r"(?m)^(\d+)\.\s.*(?:\n(?!\d+\.\s).*)*", text):
        sc = sum(math.log(1 + N / (1 + len(idx.post.get(t, ())))) for t in set(E.toks(m.group(0))) & qt)
        if sc > bs: best, bs = f"Khoản {m.group(1)}", sc
    return best

def main(mode):
    docs, idx, texts, M = build(); docs_by_key = {d["key"]: d for d in docs}; allkeys = set(docs_by_key)
    qs = [json.loads(l) for l in open(V2, encoding="utf-8")]
    t0 = time.perf_counter(); Q = np.vstack([H.embed([q["question"] for q in qs[i:i + 32]]) for i in range(0, len(qs), 32)])
    emb_batch_s = time.perf_counter() - t0
    lat, results = [], {}
    for variant in ["bm25", "dense", "hybrid", "C2", "denseR"]:
        preds = []
        for qi, q in enumerate(qs):
            a = time.perf_counter(); units, cbu = retrieve(q["question"], Q[qi], idx, M, variant, allkeys)
            lat.append(time.perf_counter() - a)
            top = units[0]; top_text = "\n".join(idx_text(texts, cbu[top]))
            preds.append({"id": q["id"], "answer": "", "cited_refs": [ref(idx, top, docs_by_key, best_clause(q["question"], top_text, idx))],
                          "retrieved_refs": [ref(idx, u, docs_by_key) for u in units[:10]],
                          "_ctx": [(u, cbu[u]) for u in units[:5]]})
        results[variant] = preds
        with open(os.path.join(HERE, f"exp3_pred_{variant}.jsonl"), "w", encoding="utf-8") as f:
            for p in preds: f.write(json.dumps({k: v for k, v in p.items() if k != "_ctx"}, ensure_ascii=False) + "\n")
    lat.sort()
    stats = {"query_embed_batch_s": round(emb_batch_s, 2), "retrieval_ms_p50": round(lat[len(lat) // 2] * 1000, 1),
             "retrieval_ms_p95": round(lat[int(.95 * len(lat))] * 1000, 1), "embed_cost_usd": H.COST["embed"]}
    print(json.dumps(stats, indent=1))
    json.dump(stats, open(os.path.join(HERE, "exp3_stats.json"), "w"), indent=1)
    if mode == "llm":
        run_llm(qs, results["denseR"], idx, texts, docs_by_key)

def idx_text(texts, ids, limit=6000):
    out, n = [], 0
    for i in sorted(ids):
        body = texts[i].split("\n", 1)[-1]
        if n + len(body) > limit:
            if not out: out.append(body[:limit])  # never return empty context for one oversized chunk
            break
        out.append(body); n += len(body)
    return out

PROMPT = """Bạn là trợ lý pháp lý. Trả lời TỪNG câu hỏi dưới đây CHỈ dựa vào các trích đoạn văn bản đi kèm câu hỏi đó.
Mỗi trích đoạn có nhãn [số hiệu | Điều]. Trích dẫn đúng số hiệu, Điều và Khoản (nếu có) chứa thông tin.
Trả về DUY NHẤT một mảng JSON, mỗi phần tử: {"id": "...", "answer": "...", "citations": [{"doc_number": "...", "article": "Điều N hoặc rỗng", "clause": "Khoản M hoặc rỗng"}]}
"""

def llm(prompt, max_tokens=16000):
    t = time.perf_counter()
    for attempt in range(6):
        try:
            r = H.post("chat/completions", {"model": GEN_MODEL, "messages": [{"role": "user", "content": prompt}],
                                            "temperature": 0, "max_tokens": max_tokens})
            if "choices" in r: break
            raise RuntimeError(str(r)[:300])
        except Exception as e:
            print("retry", attempt, str(e)[:200], flush=True); time.sleep(20 * (attempt + 1))
    else:
        raise RuntimeError("LLM failed")
    return r["choices"][0]["message"]["content"] or "", r.get("usage", {}), time.perf_counter() - t

def run_llm(qs, preds, idx, texts, docs_by_key, batch=6):
    log, out = [], []
    for b in range(0, len(qs), batch):
        parts = [PROMPT]
        for q, p in zip(qs[b:b + batch], preds[b:b + batch]):
            parts.append(f"\n===== CÂU HỎI id={q['id']}: {q['question']}")
            for u, ids in p["_ctx"]:
                parts.append(f"[{docs_by_key[u[0]]['so_hieu']} | {'' if u[1].startswith('#') else u[1]}]\n" + "\n".join(idx_text(texts, ids, 3000)))
        txt, usage, sec = llm("\n".join(parts))
        try:
            arr = json.loads(txt[txt.index("["): txt.rindex("]") + 1])
        except Exception:
            arr = []
        by = {a.get("id"): a for a in arr if isinstance(a, dict)}
        for q, p in zip(qs[b:b + batch], preds[b:b + batch]):
            a = by.get(q["id"], {})
            out.append({"id": q["id"], "answer": a.get("answer", ""), "cited_refs": a.get("citations", []), "retrieved_refs": p["retrieved_refs"]})
        log.append({"batch": b // batch, "n_q": len(qs[b:b + batch]), "sec": round(sec, 1), "usage": usage, "parsed": len(by), "prompt_chars": len("\n".join(parts))})
        print(log[-1], flush=True)
        with open(os.path.join(HERE, "exp3_pred_denseR_llm.jsonl"), "w", encoding="utf-8") as f:
            for o in out: f.write(json.dumps(o, ensure_ascii=False) + "\n")
        json.dump(log, open(os.path.join(HERE, "exp3_llm_log.json"), "w"), indent=1)

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "retrieval")
