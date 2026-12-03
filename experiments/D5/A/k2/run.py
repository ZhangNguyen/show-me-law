"""D5/B runner. base = exact copy of experiments/H/runs/complex/adaptive.py --base (frozen M2-A-final, bge-m3).
Candidates (pass 1 = the UNCHANGED base prompt, so non-triggered answers are byte-identical to base):
  R2  : rescue. If pass 1 abstains (insufficient / no verified quote, not a gate abstain): one small LLM call writes <=3
        legal-vocabulary search queries, each is ranked hybrid and adds new docs/Điều (<= CAP chars, adaptive.expand
        mechanics), then pass 2 = base prompt on the bigger context.
  R2D : same trigger, no query-writer call: queries = deterministic sub-questions (H.subquestions) or the question.
Usage: run.py <mode> <subset> <tag> [--s1]   (3 codex threads max)"""
import os, sys, json, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
H = C.H

QW = """Bạn hỗ trợ tìm kiếm văn bản pháp luật Việt Nam. Hệ thống đã tìm các văn bản/Điều dưới đây nhưng CHƯA đủ để trả lời CÂU HỎI.
Viết tối đa 3 truy vấn tìm kiếm ngắn (mỗi truy vấn 5–15 từ) cho phần còn thiếu, dùng thuật ngữ pháp lý như trong văn bản luật;
nếu câu hỏi gồm nhiều vế/nhiều văn bản thì mỗi truy vấn một vế. Không dùng công cụ. Trả về DUY NHẤT JSON: {"q": ["...", ...]}
CÂU HỎI: """

def gen(q, blocks):
    p = H.gen_prompt(q, blocks)
    txt, sec, _ = H.llm.call(p, effort=H.CFG["GEN_EFFORT"])
    return p, txt, sec, H.llm.parse_json(txt, True) or {"answer": txt, "claims": [], "insufficient": False}

def expand(W, q, sel2, blocks, queries, cap):
    """adaptive.expand (H/runs/complex) with a configurable cap"""
    V = C.qembed_bge(queries); used = 0; found = H.found_docs(W, q)
    have = {(H.E.norm_num(r["doc_number"]), r.get("article", "")) for r, _ in blocks}
    full = {H.E.norm_num(r["doc_number"]) for r, _ in blocks if r.get("path") == "toàn văn"}
    def add(ref, txt):
        nonlocal used
        if used + len(txt) > cap: return False
        blocks.append((ref, txt)); used += len(txt); return True
    for s in queries:
        u2, cbu2, db2, do2, _, s1b = H.rank(W, s, V[s], True, found or None)
        top = do2[0] if do2 else None
        if top and top not in sel2 and len(sel2) < 5 and db2.get(top, 0) >= s1b - H.GP.P["DELTA"]:
            sel2.append(top)
            if len(W.full[top]) <= H.CFG["SHORT2"]:
                if add(H.GP.ref(W, top, path="toàn văn"), W.full[top]): full.add(top)
            else: add(H.GP.ref(W, top, path="phần đầu"), W.header(top, H.CFG["HEADER_CAP"]))
        for u in [u for u in u2 if u[0] in sel2 and u[0] not in full][:2]:
            r = H.GP.unit_ref(W, u)
            if (u[0], r["article"]) in have: continue
            if add(r, H.GP.ranked_text(W.texts, cbu2.get(u, []) + [i for i in W.by_unit[u] if i not in cbu2.get(u, [])], H.CFG["UNIT_CAP"])):
                have.add((u[0], r["article"]))
    return used

def titles(W, blocks):
    seen = []
    for r, _ in blocks:
        k = H.E.norm_num(r["doc_number"]); t = f"{r['doc_number']} {W.dk[k]['head'][:120] if k in W.dk else ''} | {r.get('article', '')}"
        if t not in seen: seen.append(t)
    return "\n".join("- " + t for t in seen[:15])

def write_queries(W, q, blocks):
    p = QW + q + "\nĐÃ TÌM:\n" + titles(W, blocks) + "\n" * H.CFG["NONCE"]
    txt, sec, _ = H.llm.call(p, effort="low")
    js = H.llm.parse_json(txt, True) or {}
    qs = [str(s).strip() for s in (js.get("q") or []) if str(s).strip()][:3]
    return p, txt, sec, qs

def run(W, x, qv, mode, cap):
    q = x["question"]; c = H.contexts(W, "M2", q, qv); blocks = c["blocks"]
    reason = H.GP.gate(W, q, c["sel"], c["s1"])
    rec = {"id": x["id"], "method": mode, "calls": [], "answer": "", "cited_refs": [], "abstain": bool(reason), "abstain_reason": reason,
           "s1": round(c["s1"], 4), "support_refs": H.GP.support_refs(W, c["sel"] or []), "retrieved_refs": [r for r, _ in blocks],
           "pass2": False, "t_det_ms": round(c["t_det"] * 1000, 1)}
    if reason: return rec
    p, txt, sec, js = gen(q, blocks)
    rec["calls"].append({"kind": "gen", "in_chars": len(p), "out_chars": len(txt), "luna_s": round(sec, 1)})
    cites, bad = H.verify(js, blocks, W)
    if mode in ("R2", "R2D") and (js.get("insufficient") or not cites):
        rec["pass1_answer"] = js.get("answer", ""); n0 = len(blocks)
        if mode == "R2":
            p2, t2, s2, queries = write_queries(W, q, blocks)
            rec["calls"].append({"kind": "qw", "in_chars": len(p2), "out_chars": len(t2), "luna_s": round(s2, 1)})
        else:
            queries = H.subquestions(q) or [q]
        rec["queries"] = queries
        extra = expand(W, q, list(c["sel"]), blocks, queries or [q], cap)
        if extra:
            rec["pass2"] = True; rec["pass2_chars"] = extra; rec["pass2_blocks"] = [r for r, _ in blocks[n0:]]
            p, txt, sec, js = gen(q, blocks)
            rec["calls"].append({"kind": "gen2", "in_chars": len(p), "out_chars": len(txt), "luna_s": round(sec, 1)})
            cites, bad = H.verify(js, blocks, W)
    rec.update({"answer": js.get("answer", ""), "cited_refs": cites, "bad_claims": bad, "insufficient": bool(js.get("insufficient")),
                "retrieved_refs": [r for r, _ in blocks], "ctx_text": H.T.flat("\n".join(t for _, t in blocks))})
    if js.get("insufficient") or not cites:
        rec.update({"abstain": True, "abstain_reason": "llm insufficient / no verified quote", "cited_refs": []})
    return rec

if __name__ == "__main__":
    mode, sub, tag = sys.argv[1], sys.argv[2], sys.argv[3]; nonce = int("--s1" in sys.argv)
    cap = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--cap=")), 9000))
    assert sub in C.SUBSETS
    W = C.world(); C.set_cfg(nonce=nonce)
    qs = H.load_set(sub); Q = C.qembed_bge([x["question"] for x in qs])
    def job(x):
        try: return run(W, x, Q[x["question"]], mode, cap)
        except Exception as e: return {"id": x["id"], "error": str(e)[:300], "cited_refs": [], "retrieved_refs": [], "abstain": True, "calls": []}
    t0 = time.time()
    with ThreadPoolExecutor(int(os.environ.get("B_THREADS", 3))) as ex: res = list(ex.map(job, qs))  # BRIEF: <= 3 codex threads per side (sum over processes)
    out = os.path.join(C.RUNS, f"{tag}_{sub}.jsonl")
    with open(out, "w", encoding="utf-8") as f:
        for r in res: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(json.dumps({"out": out, "n": len(res), "errors": sum("error" in r for r in res), "pass2": sum(r.get("pass2", False) for r in res),
                      "abstain": sum(r["abstain"] for r in res), "min": round((time.time() - t0) / 60, 1)}))
