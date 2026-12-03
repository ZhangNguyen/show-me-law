"""B-PLAN step 1 (no answer generation): a small LLM 'planner' sees the question + the TITLES of what base retrieval put in
context (doc titles, Điều headings; no body text, ~0.5-1k tokens) and returns search queries ONLY for parts it judges missing.
In prod it runs in parallel with the base generation call (both start right after deterministic retrieval).
Here: planner calls for every dev5 question (NONCE 0), then 0-LLM context sufficiency of the expanded contexts.
Usage: plan.py [--limit N]   -> runs/plan_dev5.json"""
import os, sys, json, re
import numpy as np
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, run as R
H = C.H

PLAN = """Bạn kiểm tra kết quả tìm kiếm của hệ hỏi đáp văn bản pháp luật Việt Nam. Dưới đây là CÂU HỎI và DANH SÁCH các văn bản, Điều
đã lấy vào ngữ cảnh (chỉ có tiêu đề). Hãy xác định câu hỏi có vế nào CHẮC CHẮN cần một văn bản khác hoặc một Điều/nội dung
không có trong danh sách hay không (ví dụ: câu hỏi nhắc tới văn bản, cơ quan, thủ tục, mức phạt, thời hạn, hiệu lực mà danh
sách không có Điều tương ứng). Văn bản ghi "toàn văn" đã có đủ mọi Điều, không coi là thiếu.
- Nếu đủ hoặc không chắc: trả {"q": []}.
- Nếu thiếu: mỗi phần thiếu 1 truy vấn tìm kiếm ngắn (5–15 từ, thuật ngữ pháp lý như trong văn bản luật), tối đa 3.
Không dùng công cụ. Trả về DUY NHẤT JSON: {"q": [...]}
CÂU HỎI: """

def listing(W, blocks):
    docs, lines = {}, []
    for r, t in blocks:
        k = H.E.norm_num(r["doc_number"])
        if k not in docs:
            docs[k] = len(docs) + 1
            lines.append(f"[{r['doc_number']}] {W.dk[k]['head'][:150] if k in W.dk else ''}".rstrip())
        p = r.get("path") or ""
        if p == "toàn văn": lines.append("   - toàn văn"); continue
        if not r.get("article"): continue
        first = t.split("\n", 1)[0][:110]
        lines.append(f"   - {first if first.startswith(r['article']) else r['article'] + ' ' + first}")
    return "\n".join(dict.fromkeys(lines))

def plan(W, q, blocks, nonce=0):
    p = PLAN + q + "\nDANH SÁCH:\n" + listing(W, blocks) + "\n" * nonce
    txt, sec, _ = H.llm.call(p, effort="low")
    js = H.llm.parse_json(txt, True) or {}
    qs = [str(s).strip() for s in (js.get("q") or []) if str(s).strip()][:3]
    return {"in_chars": len(p), "out_chars": len(txt), "luna_s": round(sec, 1)}, qs

if __name__ == "__main__":
    lim = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--limit=")), 0)) or None
    W = C.world(); C.set_cfg(); qs = H.load_set("dev5")[:lim]; Q = C.qembed_bge([x["question"] for x in qs])
    ctx0 = {r["id"]: r for r in json.load(open(os.path.join(C.RUNS, "ctx0_dev5.json"), encoding="utf-8"))}
    base = {}
    for x in qs:
        c = H.contexts(W, "M2", x["question"], Q[x["question"]]); base[x["id"]] = (c, list(c["blocks"]))
    def job(x):
        c, b = base[x["id"]]
        if H.GP.gate(W, x["question"], c["sel"], c["s1"]): return x["id"], None, []
        return (x["id"],) + plan(W, x["question"], b)
    with ThreadPoolExecutor(int(os.environ.get("B_THREADS", 3))) as ex: got = {i: (call, q) for i, call, q in ex.map(job, qs)}
    allq = [s for _, q in got.values() for s in q]; C.qembed_bge(allq)  # single writer
    rows = []
    for x in qs:
        call, pq = got[x["id"]]; c, b0 = base[x["id"]]; q = x["question"]
        r = {"id": x["id"], "cat": ctx0[x["id"]]["cat"], "sub": ctx0[x["id"]]["sub"], "answerable": ctx0[x["id"]]["answerable"],
             "base": ctx0[x["id"]]["base"], "K20": ctx0[x["id"]]["K20"], "call": call, "q": pq}
        if pq:
            tok = lambda bb: round(len(H.gen_prompt(q, bb)) / 3)
            b = list(b0); R.expand(W, q, list(c["sel"]), b, pq, 9000); r["P"] = {"suff": C.suff(x, b), "tok": tok(b)}
            C.set_cfg({"TOP1": 20, "TOPN": 5}); c2 = H.contexts(W, "M2", q, Q[q]); b = list(c2["blocks"])
            R.expand(W, q, list(c2["sel"]), b, pq, 9000); C.set_cfg(); r["PK"] = {"suff": C.suff(x, b), "tok": tok(b)}
        rows.append(r)
    json.dump(rows, open(os.path.join(C.RUNS, "plan_dev5.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    A = [r for r in rows if r["answerable"]]; trig = [r for r in rows if r["q"]]; bad = [r for r in A if not r["base"]["suff"]]
    print(f"trigger {len(trig)}/{len(rows)}; on base-insufficient {sum(bool(r['q']) for r in bad)}/{len(bad)}; on unanswerable {sum(bool(r['q']) for r in rows if not r['answerable'])}")
    for v in ("P", "PK"):
        s = sum((r[v] if r["q"] else r["base"])["suff"] for r in A)
        print(v, f"suff {s}/{len(A)} (base {sum(r['base']['suff'] for r in A)}); lost {[r['id'] for r in A if r['q'] and r['base']['suff'] and not r[v]['suff']]}")
    print("planner in_tok mean", round(np.mean([r["call"]["in_chars"] / 3 for r in rows if r["call"]])), "out_tok", round(np.mean([r["call"]["out_chars"] / 3 for r in rows if r["call"]])))
