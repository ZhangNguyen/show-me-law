r"""Post-debate run (Agent C): converged architecture, default branch, AS-IS, on legal_benchmark_complex (31 q).
Reads ONLY the `question` field. Pipeline: regex số hiệu router -> dense Điều top-5 (qwen3-embedding-8b) -> + intra-doc
cross-refs (max +3) -> + VBHN footnotes [n] -> + header of the docs in top-5 (max 2) -> nemotron-3-ultra:free,
batched ~6-7 questions/request (accuracy only; no latency). Only prompt change vs round 2: allowed abstention.
Progress is saved after each batch; rerun resumes. Output: complex_pred_C.jsonl (score.py format).
Run: C:\AI\LegalRAG\experiments\C\.venv\Scripts\python.exe C:\AI\LegalRAG\experiments\C\exp11_complex.py
"""
import os, sys, json, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exp1_bm25 as E, exp2_hybrid as H, exp3_v2 as X
from exp9_context import ranked_text, XREF

HERE = os.path.dirname(os.path.abspath(__file__))
GOLD = r"C:\AI\LegalRAG\data\eval\legal_benchmark_complex.jsonl"
OUT = os.path.join(HERE, "complex_pred_C.jsonl"); LOG = os.path.join(HERE, "complex_log.json")
PROMPT = X.PROMPT + ('Nếu các trích đoạn KHÔNG chứa thông tin trả lời câu hỏi (ví dụ khác địa phương, khác đối tượng), '
                     'trả answer = "Không có trong dữ liệu" và citations = [].\n')
BATCHES = [7, 6, 6, 6, 6]  # 5 requests = remaining shared free quota

def contexts(qs):
    docs, idx, texts, M = X.build(); dk = {d["key"]: d for d in docs}; allkeys = set(dk)
    full = {d["key"]: E.extract(os.path.join(E.RAW, d["file"])) for d in docs}
    fn = {k: {m.group(1): l for l in t.split("\n") for m in [re.match(r"^\[(\d+)\]", l)] if m} for k, t in full.items()}
    by_unit = {}
    for i, m in enumerate(idx.meta): by_unit.setdefault(X.unit(m), []).append(i)
    head = {d["key"]: texts[next(i for i, m in enumerate(idx.meta) if m["key"] == d["key"] and m["ci"] == 0)].split("\n", 1)[-1][:1000] for d in docs}
    Q = H.embed([q["question"] for q in qs])
    out = []
    for q, qv in zip(qs, Q):
        units, cbu = X.retrieve(q["question"], qv, idx, M, "denseR", allkeys)
        top = units[:5]
        blocks = [(u, ranked_text(texts, cbu[u] + [i for i in by_unit[u] if i not in cbu[u]], 6000)) for u in top]
        extra = []
        for u in top[:3]:
            extra += [(u[0], f"Điều {n}") for n in XREF.findall(" ".join(texts[i] for i in by_unit[u]))]
        if not top[0][1].startswith("#"):
            extra += [x for x in by_unit if x[0] == top[0][0] and re.search(rf"\b{top[0][1]}\b", " ".join(texts[i] for i in by_unit[x]))]
        extra = [x for x in dict.fromkeys(extra) if x in by_unit and x not in top][:3]
        blocks += [(x, ranked_text(texts, by_unit[x], 6000)) for x in extra]
        body = "\n".join(t for _, t in blocks)
        marks = sorted(set(re.findall(r"\[(\d+)\]", body)))
        notes = [fn[top[0][0]][n] for n in marks if n in fn[top[0][0]]]
        hdocs = list(dict.fromkeys(u[0] for u in top))[:2]
        ctx = "".join(f"[{dk[k]['so_hieu']} | phần đầu văn bản]\n{head[k]}\n" for k in hdocs)
        ctx += "".join(f"[{dk[u[0]]['so_hieu']} | {'' if u[1].startswith('#') else u[1]}]\n{t}\n" for u, t in blocks)
        if notes: ctx += f"[{dk[top[0][0]]['so_hieu']} | chú thích]\n" + "\n".join(notes)
        out.append({"ctx": ctx, "retrieved_refs": [X.ref(idx, u, dk) for u in top + extra]})
    return out

def main():
    qs = [{"id": g["id"], "question": g["question"]} for g in (json.loads(l) for l in open(GOLD, encoding="utf-8"))]  # question only
    ctxs = contexts(qs)
    done = {json.loads(l)["id"]: json.loads(l) for l in open(OUT, encoding="utf-8")} if os.path.exists(OUT) else {}
    log = json.load(open(LOG)) if os.path.exists(LOG) else []
    b = 0
    for n in BATCHES:
        chunk = list(zip(qs[b:b + n], ctxs[b:b + n])); b += n
        if all(q["id"] in done for q, _ in chunk): continue
        prompt = PROMPT + "".join(f"\n===== CÂU HỎI id={q['id']}: {q['question']}\n{c['ctx']}" for q, c in chunk)
        try:
            txt, usage, sec = X.llm(prompt)
        except Exception as e:
            print("STOP (quota/error), progress saved:", str(e)[:200]); break
        try:
            arr = json.loads(txt[txt.index("["): txt.rindex("]") + 1])
        except Exception:
            arr = []
        by = {a.get("id"): a for a in arr if isinstance(a, dict)}
        for q, c in chunk:
            a = by.get(q["id"], {})
            done[q["id"]] = {"id": q["id"], "answer": a.get("answer", ""), "cited_refs": a.get("citations", []), "retrieved_refs": c["retrieved_refs"]}
        log.append({"batch_ids": [q["id"] for q, _ in chunk], "sec": round(sec, 1), "prompt_tokens": usage.get("prompt_tokens"),
                    "completion_tokens": usage.get("completion_tokens"), "parsed": len(by), "prompt_chars": len(prompt)})
        print(log[-1], flush=True)
        with open(OUT, "w", encoding="utf-8") as f:
            for q in qs:
                if q["id"] in done: f.write(json.dumps(done[q["id"]], ensure_ascii=False) + "\n")
        json.dump(log, open(LOG, "w"), indent=1)
    print("embed_cost_usd", H.COST["embed"], "answered", len(done), "/", len(qs))

if __name__ == "__main__":
    main()
