"""D5/C: M2-A-final (bge-m3) generation with prompt variants. Retrieval = frozen M2-A-final via experiments/H/h_core (read-only import),
exactly as experiments/H/runs/complex/adaptive.py --base. LLM = gpt-6-luna via codex (D5/C/llm.py, own cache, H/H2 caches read as seed).
Usage: gen.py <set> <tag> [--s1] [--prompt v2|v4] [--policy strict|partial] [--ids a,b]   set in {dev4, holdout3, holdout4, dev5}; out = runs/<tag>_<set>.jsonl"""
import os, sys, json, hashlib, threading, urllib.request, time, argparse
import numpy as np
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); H_DIR = r"C:\LegalRAG\experiments\H"
import importlib.util  # load D5/C/llm.py as "llm" BEFORE h_core so h_core's `import llm` never touches the H cache
_spec = importlib.util.spec_from_file_location("llm", os.path.join(HERE, "llm.py")); LLM = importlib.util.module_from_spec(_spec)
sys.modules["llm"] = LLM; _spec.loader.exec_module(LLM)
sys.path.insert(0, os.path.join(H_DIR, "vendor")); sys.path.insert(0, H_DIR)
import h_core as H
assert H.llm is LLM and LLM.CACHE_P.startswith(HERE)  # never write the H cache
H.SETS["holdout4"] = ["holdout4_blind.jsonl"]; H.SETS["dev5"] = H.SETS["dev4"] + ["holdout3_blind.jsonl", "holdout4_blind.jsonl"]
ap = argparse.ArgumentParser(); ap.add_argument("set"); ap.add_argument("tag"); ap.add_argument("--s1", action="store_true")
ap.add_argument("--prompt", default="v2"); ap.add_argument("--ids", default=""); ap.add_argument("--workers", type=int, default=3)
ap.add_argument("--refs", default="block", help="block = M2-A-final retrieved_refs (one ref per context block); expand = a 'toàn văn' "
                "block is reported as the Điều of that document it contains, in dense rank order (reporting only: prompt unchanged)")
ap.add_argument("--no-llm", action="store_true", help="retrieval/refs only (no LLM call): used to re-report retrieved_refs of an existing run")
ap.add_argument("--policy", default="strict", help="strict = M2-A-final (insufficient or no verified quote -> abstain); "
                "partial = abstain only when no claim verifies (an `insufficient` answer that still has verified quotes is kept)")
A = ap.parse_args()
FROZEN = json.load(open(os.path.join(H_DIR, "runs", "FROZEN_d4.json"), encoding="utf-8"))["configs"]["M2-A-final"]["cfg"]
H.CFG.update(FROZEN); H.CFG["NONCE"] = int(A.s1); H.GP.P.update({"S1_HARD": H.CFG["S1_HARD"], "S1_LOW": H.CFG["S1_LOW"]})

# v4 (C round 1): targets the failure modes read on holdout4 base (C_round1 §2): all-or-nothing `insufficient` on partly answerable
# questions, omitted conditions/limbs under the 60-word cap, bare "Có/Không" polarity errors, refusal to map lay wording to the legal term.
PROMPT_V4 = """Bạn là trợ lý pháp lý. CHỈ dùng các khối ngữ cảnh dưới đây (mỗi khối có mã [B#] và nhãn văn bản).
Trả về DUY NHẤT JSON: {"answer": "...", "claims": [{"block": "B#", "quote": "..."}], "insufficient": false}
- answer: trả lời ĐỦ từng ý được hỏi, theo thứ tự câu hỏi; mỗi ý nêu kết luận kèm điều kiện, ngoại lệ, số liệu, thời hạn mà ngữ cảnh gắn với ý đó. Ngắn gọn, tối đa 60 từ cho mỗi ý được hỏi.
- Câu hỏi có/không: mở đầu bằng kết luận rõ nghĩa (vd. "Không còn hiệu lực", "Được", "Không được"), không chỉ ghi "Có"/"Không".
- Câu hỏi kể tình huống bằng từ ngữ đời thường: xác định khái niệm pháp lý tương ứng trong ngữ cảnh rồi áp dụng quy định vào đúng tình huống (số lượng, thời điểm, loại chủ thể) để ra kết quả cụ thể.
- claims: mỗi văn bản, mỗi Điều/Khoản mà answer dựa vào phải có ít nhất 1 claim riêng (kể cả Điều quy định hiệu lực/thời điểm áp dụng nếu answer nói về hiệu lực). quote = 5–25 từ chép NGUYÊN VĂN liên tục từ khối đó, không thêm "...".
- Nếu ngữ cảnh chỉ đủ cho MỘT PHẦN câu hỏi: vẫn trả lời phần có căn cứ (kèm claim), nói rõ phần nào ngữ cảnh không nêu, insufficient=false.
- Chỉ đặt insufficient=true, claims=[] khi ngữ cảnh không trả lời được phần nào (khác địa phương/đối tượng, không có quy định hoặc số liệu được hỏi).
"""
# v5 = v4 without the two partial-answer bullets (v4 made the LLM "answer" 4/6 unanswerable holdout4 questions with a citation:
# U counts any cite as answered); keeps v2's insufficient rule. Partial answers are handled deterministically by --policy partial.
PROMPT_V5 = PROMPT_V4.split("- Nếu ngữ cảnh chỉ đủ")[0] + "- Nếu ngữ cảnh không đủ (khác địa phương/đối tượng, không có số liệu) thì insufficient=true, claims=[].\n"
if A.prompt == "v5": H.PROMPT_V2 = PROMPT_V5
if A.prompt == "v4": H.PROMPT_V2 = PROMPT_V4  # gen_prompt looks PROMPT_V2 up at call time (CFG PROMPT stays "v2")

QCACHE = os.path.join(HERE, "qemb_bge_C.npz"); LOCK = threading.Lock()  # own cache (seeded from H/runs/emb_k20/qemb_bge.npz)
key = lambda q: hashlib.sha1(q.encode("utf-8")).hexdigest()
def qembed_bge(qs):
    with LOCK:
        cache = dict(np.load(QCACHE)) if os.path.exists(QCACHE) else {}
        todo = [q for q in dict.fromkeys(qs) if key(q) not in cache]
        for q in todo:
            body = json.dumps({"model": "bge-m3", "input": [q], "truncate": True}).encode()
            r = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11434/api/embed", body, {"Content-Type": "application/json"}), timeout=120))
            cache[key(q)] = np.array(r["embeddings"][0], dtype=np.float32)
        if todo: np.savez(QCACHE, **cache)
    return {q: cache[key(q)] / np.linalg.norm(cache[key(q)]) for q in qs}

def run(W, x, qv):
    q = x["question"]; c = H.contexts(W, "M2", q, qv); blocks = c["blocks"]
    reason = H.GP.gate(W, q, c["sel"], c["s1"])
    rec = {"id": x["id"], "method": "M2", "calls": [], "answer": "", "cited_refs": [], "abstain": bool(reason), "abstain_reason": reason,
           "s1": round(c["s1"], 4), "support_refs": H.GP.support_refs(W, c["sel"] or []), "retrieved_refs": [r for r, _ in blocks]}
    if A.refs == "expand":
        out = []
        for r, _ in blocks:
            if r.get("path") == "toàn văn":
                k = H.E.norm_num(r["doc_number"]); us = [H.GP.unit_ref(W, u) for u in c["units"] if u[0] == k]
                out += [dict(u, path="toàn văn") for u in us if u.get("article")] or [r]
            else: out.append(r)
        rec["retrieved_refs"] = [dict(t) for t in {json.dumps(x, sort_keys=True, ensure_ascii=False): x for x in out}.values()]
    if reason or A.no_llm: return rec
    p = H.gen_prompt(q, blocks); txt, sec, cached = LLM.call(p, effort=H.CFG["GEN_EFFORT"])
    js = LLM.parse_json(txt, True) or {"answer": txt, "claims": [], "insufficient": False}
    rec["calls"].append({"kind": "gen", "in_chars": len(p), "out_chars": len(txt), "luna_s": round(sec, 1), "cached": cached})
    cites, bad = H.verify(js, blocks, W)
    rec.update({"answer": js.get("answer", ""), "cited_refs": cites, "bad_claims": bad, "n_claims": len(js.get("claims") or []),
                "insufficient": bool(js.get("insufficient")), "ctx_text": H.T.flat("\n".join(t for _, t in blocks))})
    if (js.get("insufficient") and A.policy == "strict") or not cites:
        rec.update({"abstain": True, "abstain_reason": "llm insufficient / no verified quote", "cited_refs": []})
    return rec

if __name__ == "__main__":
    W = H.HWorld(); M = np.load(r"C:\LegalRAG\data\index\bge-m3\vectors.npy"); assert M.shape[0] == len(W.texts); W.M = M
    qs = H.load_set(A.set)
    if A.ids: qs = [x for x in qs if x["id"] in A.ids.split(",")]
    Q = qembed_bge([x["question"] for x in qs])
    def job(x):
        try: return run(W, x, Q[x["question"]])
        except Exception as e: return {"id": x["id"], "error": str(e)[:300], "cited_refs": [], "retrieved_refs": [], "abstain": True, "calls": []}
    t0 = time.time()
    with ThreadPoolExecutor(A.workers) as ex: res = list(ex.map(job, qs))
    os.makedirs(os.path.join(HERE, "runs"), exist_ok=True)
    out = os.path.join(HERE, "runs", f"{A.tag}_{A.set}.jsonl")
    with open(out, "w", encoding="utf-8") as f:
        for r in res: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(json.dumps({"out": out, "n": len(res), "errors": sum("error" in r for r in res), "abstain": sum(r["abstain"] for r in res),
                      "cached": sum(c.get("cached", False) for r in res for c in r["calls"]), "min": round((time.time() - t0) / 60, 1)}))
