"""Chạy baseline RAG thường: embed câu hỏi -> top-k chunk (tích vô hướng) -> một lệnh gọi gpt-6-luna.
  python experiments/BASELINE/run_baseline.py --ids h2_vr_04,basic_001,h3_un_05   # smoke test 3 câu -> pred_smoke_B1.jsonl
  python experiments/BASELINE/run_baseline.py                                     # đủ 65 câu -> pred_baseline.jsonl (chạy tiếp được)
  --variant B2: nhãn đoạn thêm '| Điều N'. --limit N. --dry-run: không gọi API."""
import argparse, json, random, sys, time
import numpy as np
import common as C
from questions import load_65

PROMPT = """Bạn là trợ lý pháp lý. Dùng các đoạn trích dưới đây để trả lời câu hỏi.
Trả về DUY NHẤT JSON: {"answer": "...", "citations": [{"doc_number": "...", "article": "Điều N"}]}
- answer: ngắn gọn, tối đa 500 từ.
- citations: các văn bản và Điều mà answer dựa vào; doc_number ghi đúng như nhãn đoạn trích; article dạng "Điều N", để "" nếu không xác định được.
Không dùng công cụ.
CÂU HỎI: {q}
"""


def build_prompt(q, chunks, variant):
    head = PROMPT.replace("{q}", q)
    parts = []
    for i, c in enumerate(chunks):
        lab = f"[C{i}] Văn bản: {c['so_hieu']}"
        if variant == "B2" and c.get("dieu"):
            lab += f" | {c['dieu']}"
        parts.append(lab + "\n" + c["text"])
    return head + "\n" + "\n\n".join(parts)


def parse_answer(text):
    """Trả (answer, citations[{doc_number,article,clause}], parse_ok)."""
    j = C.parse_json(text)
    if not j or "answer" not in j:
        return (text or "") if isinstance(text, str) else "", [], False
    cites, seen = [], set()
    raw = j.get("citations")
    for c in raw if isinstance(raw, list) else []:
        if not isinstance(c, dict):
            continue
        d, ar = str(c.get("doc_number") or "").strip(), str(c.get("article") or "").strip()
        if (d, ar) in seen or not d:
            continue
        seen.add((d, ar)); cites.append({"doc_number": d, "article": ar, "clause": ""})
    return str(j.get("answer") or ""), cites, True


def norm(v):
    return v / (np.linalg.norm(v) + 1e-12)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", default="B1", choices=["B1", "B2"])
    ap.add_argument("--limit", type=int); ap.add_argument("--ids"); ap.add_argument("--out"); ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--k", type=int)
    ap.add_argument("--tune-k", action="store_true", help="đặt k MỘT lần từ median in_tok của pred_smoke_B1.jsonl (không dùng điểm)")
    a = ap.parse_args()
    if a.tune_k:
        c0 = C.load_config()
        if c0.get("k_tuned"):
            sys.exit(f"DỪNG: k đã chỉnh một lần (k={c0['k']}): {c0.get('k_reason')}")
        toks = sorted(r["in_tok"] for r in C.read_jsonl(C.HERE / "pred_smoke_B1.jsonl"))
        med = toks[len(toks) // 2]
        newk = max(8, min(16, round(c0.get("k", 12) * 7030 / med)))
        C.update_config(k=newk, k_tuned=True, k_reason=f"median in_tok smoke 3 câu = {med}; chọn k để median gần 7030 (median in_tok mỗi lệnh gọi của hệ thống, ĐO), kẹp trong 8-16; không dùng điểm")
        print(f"median in_tok smoke = {med}; k: {c0.get('k', 12)} -> {newk} (đã ghi config.json)")
        return
    cfg = C.load_config()
    k = a.k or cfg.get("k", 12)
    assert 8 <= k <= 16, k
    items = load_65()
    if a.ids:
        want = set(a.ids.split(","))
        items = [i for i in items if i["id"] in want]
        assert len(items) == len(want), "không tìm thấy đủ id"
    if a.limit:
        items = items[:a.limit]
    suffix = "" if a.variant == "B1" else "_B2"
    out = C.HERE / (a.out or (f"pred_smoke_{a.variant}.jsonl" if a.ids else f"pred_baseline{suffix}.jsonl"))
    chunks = C.read_jsonl(C.HERE / "chunks.jsonl")

    if a.dry_run:
        rnd = random.Random(0)
        tot_in = 0
        for it in items:
            p = build_prompt(it["question"], rnd.sample(chunks, k), a.variant)
            tot_in += len(p) / C.CHARS_PER_TOK
        n = len(items); avg = tot_in / n
        print(f"[dry-run] {n} câu, k={k}, biến thể {a.variant}; {n} lệnh embed câu hỏi (không đáng kể) + {n} lệnh gen")
        print(f"  prompt trung bình ~{avg:,.0f} token vào [ƯT, chunk ngẫu nhiên thay thế vì chưa có vector; hệ thống thật: median 7030, max 22811 ĐO]")
        for outt in (300, 1500):
            print(f"  chi phí gen ước (trần trên, {outt} token ra/câu): {n * (avg * C.LUNA_IN_USD + outt * C.LUNA_OUT_USD):.3f} USD  (trần gen {C.SUBCAP['gen']})")
        ex = build_prompt(items[0]["question"], chunks[:2], a.variant)
        print("--- mẫu prompt (2 chunk) ---\n" + ex[:900])
        return

    C.need_key()
    meta = json.loads((C.HERE / "chunk_vecs.json").read_text(encoding="utf-8"))
    if meta["chunks_sha1"] != C.sha1_file(C.HERE / "chunks.jsonl"):
        sys.exit("DỪNG: chunk_vecs.npy cũ so với chunks.jsonl (sha1 khác); chạy lại embed_chunks.py")
    V = np.load(C.HERE / "chunk_vecs.npy")
    assert V.shape[0] == len(chunks)
    done = set()
    if out.exists() and not a.ids:
        done = {(r["set"], r["id"]) for r in C.read_jsonl(out)}
    mode = "w" if (a.ids or not out.exists()) else "a"
    with open(out, mode, encoding="utf-8", newline="\n") as fo:
        for n, it in enumerate(items):
            if (it["set"], it["id"]) in done:
                continue
            t0 = time.time()
            r, ie = C.post("/embeddings", {"model": C.EMB_MODEL, "input": [it["question"]]}, "embed", est=0.001)
            q = norm(np.array(r["data"][0]["embedding"], dtype=np.float32))
            ms_embed = ie["ms"] if not ie["cached"] else int((time.time() - t0) * 1000)
            top = np.argsort(-(V @ q))[:k]
            sel = [chunks[int(i)] for i in top]
            prompt = build_prompt(it["question"], sel, a.variant)
            est = len(prompt) / C.CHARS_PER_TOK * C.LUNA_IN_USD + 3000 * C.LUNA_OUT_USD
            body = {"model": C.GEN_MODEL, "messages": [{"role": "user", "content": prompt}], "reasoning": {"effort": "low"}, "max_tokens": 8000, "stream": False}
            resp, ig = C.post("/chat/completions", body, "gen", est=est)
            mdl = resp.get("model", "")
            assert "luna" in mdl, f"model trả về không phải luna: {mdl}"
            ch = (resp.get("choices") or [{}])[0]
            text = (ch.get("message") or {}).get("content") or ""
            ans, cites, ok = parse_answer(text)
            row = {"set": it["set"], "id": it["id"], "q": it["question"],
                   "final": {"abstain": False, "answer": ans, "cited_refs": cites,
                             "retrieved_refs": [{"doc_number": c["so_hieu"], "article": (c["dieu"] if a.variant == "B2" else ""), "clause": ""} for c in sel]},
                   "parse_ok": ok, "in_tok": ig["in_tok"], "out_tok": ig["out_tok"], "cost_usd": ig.get("cost_orig", ig["cost"]) + ie.get("cost_orig", ie["cost"]),
                   "ms_embed": ms_embed, "ms_gen": ig["ms"], "cached": ig["cached"], "finish": ch.get("finish_reason"), "model": mdl,
                   "raw": text if not ok else ""}
            fo.write(json.dumps(row, ensure_ascii=False) + "\n"); fo.flush()
            print(f"{n + 1}/{len(items)} {it['id']} in={ig['in_tok']} out={ig['out_tok']} parse_ok={ok} cites={len(cites)} {ig['ms']}ms cost={ig['cost']:.5f}", flush=True)
    toks = sorted(r["in_tok"] for r in C.read_jsonl(out))
    print(f"xong -> {out.name}. median in_tok = {toks[len(toks) // 2] if toks else 0}; tổng đã chi {C.spent():.4f} USD (gen {C.spent('gen'):.4f})")


if __name__ == "__main__":
    main()
