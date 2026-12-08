"""LLM judge mù, chấm từng câu (pointwise): 65 câu trả lời của hệ thống + 65 của baseline, xáo bằng random.Random(14).
Judge chỉ thấy: câu hỏi, đáp án mẫu, câu trả lời. Hiệu chuẩn: so nhãn judge của hệ thống với experiments/EVAL/graded.csv.
  python experiments/BASELINE/judge.py --dry-run      # dựng judge_items.jsonl, in ước lượng token/chi phí, không gọi API
  python experiments/BASELINE/judge.py                # gọi API (chạy tiếp được nhờ cache)"""
import argparse, csv, json, random, re, sys
import common as C
from questions import load_65, system_text

PROMPT = """Bạn là người chấm. So câu trả lời với đáp án mẫu. Câu CÓ đáp án: dung_du (đủ mọi ý chính, không sai), thieu_y (đúng nhưng thiếu ít nhất một ý chính), sai (có thông tin trái đáp án), tu_choi_nham (không trả lời). Câu NGOÀI KHO (đáp án mẫu nói không có trong kho): tu_choi_dung hoặc tra_loi_bia. Trả JSON {"label":..., "ly_do":"≤40 từ"}.

CÂU HỎI: __Q__

ĐÁP ÁN MẪU: __GT__

CÂU TRẢ LỜI CẦN CHẤM: __A__
"""
LABELS = {"dung_du", "thieu_y", "sai", "tu_choi_nham", "tu_choi_dung", "tra_loi_bia"}
MANUAL2JUDGE = {"đúng và đủ": "dung_du", "thiếu ý": "thieu_y", "từ chối đúng": "tu_choi_dung", "sai": "sai", "từ chối nhầm": "tu_choi_nham", "trả lời bịa": "tra_loi_bia"}
IN_P, OUT_P = None, None  # đơn giá runtime (USD/token) lấy từ /models


def build_items(baseline_path):
    its = load_65()
    base = {}
    if baseline_path.exists():
        base = {(r["set"], r["id"]): r for r in C.read_jsonl(baseline_path)}
    rows = []
    for it in its:
        rows.append({"src": "system", "key": it["key"], "set": it["set"], "id": it["id"], "question": it["question"], "ground_truth": it["ground_truth"], "answer": system_text(it)})
        b = base.get((it["set"], it["id"]))
        rows.append({"src": "baseline", "key": it["key"], "set": it["set"], "id": it["id"], "question": it["question"], "ground_truth": it["ground_truth"],
                     "answer": (b["final"]["answer"] if b else "<CHƯA CÓ pred_baseline>")})
    random.Random(14).shuffle(rows)
    for n, r in enumerate(rows):
        r["item"] = f"J{n:03d}"
    return rows


def prompt_of(r):  # CHỈ 3 trường, không lộ nguồn
    return PROMPT.replace("__Q__", r["question"]).replace("__GT__", r["ground_truth"]).replace("__A__", r["answer"] or "(trống)")


def pick_model():
    pref = C.load_config().get("judge_model_preferred", "openai/gpt-6.1-sol")
    ms = C.get("/models")["data"]
    by = {m["id"]: m for m in ms}
    if pref in by:
        C.update_config(judge_model=pref, judge_model_reason="có sẵn trong /models")
        return pref, by[pref]
    cand = [m for m in ms if m["id"].startswith("openai/") and not re.search(r"luna|mini|nano|embed|image|audio|oss|realtime|tts|whisper|codex|search|deep", m["id"])]
    cand.sort(key=lambda m: m.get("created", 0), reverse=True)
    if not cand:
        sys.exit("DỪNG: không có model OpenAI phù hợp làm judge")
    m = cand[0]
    C.update_config(judge_model=m["id"], judge_model_reason=f"{pref} không có trong /models; chọn model OpenAI mới nhất không phải luna/mini/nano: {m['id']}")
    return m["id"], m


def calibrate(rows, items_by_key):
    """So nhãn judge (hệ thống) với graded.csv. Trả (x, n, list bất đồng)."""
    with open(C.ROOT / "experiments" / "EVAL" / "graded.csv", encoding="utf-8-sig", newline="") as f:
        man = {r["id"]: r["ket_qua_cham_tay"] for r in csv.DictReader(f)}
    agree, n, dis = 0, 0, []
    for r in rows:
        if r["src"] != "system":
            continue
        n += 1
        m = MANUAL2JUDGE.get(man.get(r["key"], ""), "?")
        if r.get("label") == m:
            agree += 1
        else:
            dis.append({"key": r["key"], "judge": r.get("label"), "manual": man.get(r["key"]), "ly_do": r.get("ly_do")})
    return agree, n, dis


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--pred", default="pred_baseline.jsonl"); a = ap.parse_args()
    rows = build_items(C.HERE / a.pred)
    with open(C.HERE / "judge_items.jsonl", "w", encoding="utf-8", newline="\n") as f:  # chứa cả nguồn (src) để ghép lại; prompt KHÔNG chứa
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    if a.dry_run:
        tin = sum(len(prompt_of(r)) for r in rows) / C.CHARS_PER_TOK
        print(f"[dry-run] {len(rows)} mục (65 hệ thống + 65 baseline), xáo seed 14; ghi judge_items.jsonl")
        print(f"  token vào ước ~{tin:,.0f} (~{tin / len(rows):,.0f}/mục) [ƯT]; token ra giả định 400-1500/mục kể cả suy luận [giả định]")
        for pi, po in ((1.0, 5.0), (2.5, 10.0), (5.0, 25.0)):
            lo = tin * pi / 1e6 + len(rows) * 400 * po / 1e6; hi = tin * pi / 1e6 + len(rows) * 1500 * po / 1e6
            print(f"  nếu giá {pi}/{po} USD mỗi 1M token vào/ra: {lo:.2f}-{hi:.2f} USD (trần judge {C.SUBCAP['judge']}); giá thật lấy từ /models khi chạy")
        print("  mẫu prompt (mục đầu):\n" + prompt_of(rows[0])[:700])
        if "<CHƯA CÓ" in json.dumps(rows[:5], ensure_ascii=False):
            print("  (lưu ý: chưa có pred_baseline.jsonl nên câu trả lời baseline là chỗ giữ chỗ; chạy lại judge.py sau khi có baseline)")
        return
    C.need_key()
    if any("<CHƯA CÓ" in r["answer"] for r in rows):
        sys.exit("DỪNG: chưa có đủ pred_baseline.jsonl")
    model, meta = pick_model()
    pr = meta.get("pricing") or {}
    pin, pout = float(pr.get("prompt") or 5e-6), float(pr.get("completion") or 25e-6)
    print(f"judge = {model}; giá/1M vào {pin * 1e6:.2f}, ra {pout * 1e6:.2f} USD")
    out = []
    with open(C.HERE / "judge_out.jsonl", "w", encoding="utf-8", newline="\n") as fo:
        for n, r in enumerate(rows):
            p = prompt_of(r)
            body = {"model": model, "messages": [{"role": "user", "content": p}], "reasoning": {"effort": "low"}, "temperature": 0, "max_tokens": 4000}
            est = len(p) / C.CHARS_PER_TOK * pin + 1500 * pout
            resp, info = C.post("/chat/completions", body, "judge", est=est)
            text = ((resp.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
            j = C.parse_json(text) or {}
            lab = str(j.get("label") or "").strip()
            o = {"item": r["item"], "src": r["src"], "key": r["key"], "set": r["set"], "id": r["id"], "label": lab if lab in LABELS else None,
                 "ly_do": j.get("ly_do"), "raw": "" if lab in LABELS else text, "cost": info["cost"], "model": resp.get("model")}
            out.append(o); fo.write(json.dumps(o, ensure_ascii=False) + "\n"); fo.flush()
            print(f"{n + 1}/{len(rows)} {r['item']} {o['label']} cost={info['cost']:.5f} tổng judge={C.spent('judge'):.3f}", flush=True)
    x, n, dis = calibrate(out, None)
    print(f"\nHiệu chuẩn judge vs chấm tay (hệ thống): đồng ý {x}/{n}")
    for d in dis:
        print("  bất đồng:", d)
    print("nhãn không phân tích được:", [o["item"] for o in out if o["label"] is None])


if __name__ == "__main__":
    main()
