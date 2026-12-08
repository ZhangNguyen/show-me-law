"""Gộp metrics.json + judge_out.jsonl + chi phí/độ trễ -> summary.json, và viết bản nháp docs/research/14_baseline_plain_rag.md.
Chạy: python experiments/BASELINE/summarize.py [--pred pred_baseline.jsonl]. Không gọi mạng. Không sửa RESULTS_LOG.md."""
import argparse, json, statistics
from collections import Counter
import common as C
from questions import load_65
from judge import calibrate

LAB_ORDER = ["dung_du", "thieu_y", "sai", "tu_choi_nham", "tu_choi_dung", "tra_loi_bia", None]


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p * (len(xs) - 1))))]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--pred", default="pred_baseline.jsonl"); a = ap.parse_args()
    items = load_65()
    M = json.loads((C.HERE / "metrics.json").read_text(encoding="utf-8"))
    cfg = C.load_config()
    rows = C.read_jsonl(C.HERE / a.pred)
    J = C.read_jsonl(C.HERE / "judge_out.jsonl") if (C.HERE / "judge_out.jsonl").exists() else []
    S = {"config": cfg, "metrics": M}
    # judge
    if J:
        S["judge_labels"] = {src: dict(Counter(str(j["label"]) for j in J if j["src"] == src)) for src in ("system", "baseline")}
        oos = {(i["set"], i["id"]) for i in items if not i["gold_refs"]}
        S["judge_oos"] = {src: dict(Counter(str(j["label"]) for j in J if j["src"] == src and (j["set"], j["id"]) in oos)) for src in ("system", "baseline")}
        x, n, dis = calibrate(J, None)
        S["judge_vs_manual"] = {"agree": x, "n": n, "disagreements": dis}
    # chi phí, độ trễ, token
    lat = [r["ms_embed"] + r["ms_gen"] for r in rows]
    S["baseline_cost"] = {"mean_usd_per_q": sum(r["cost_usd"] for r in rows) / len(rows), "total_usd": sum(r["cost_usd"] for r in rows), "n": len(rows)}
    S["baseline_latency_ms"] = {"p50": statistics.median(lat), "p95": pct(lat, 0.95)}
    S["baseline_in_tok"] = {"median": statistics.median(r["in_tok"] for r in rows), "max": max(r["in_tok"] for r in rows)}
    sc = [i["system_cost"] for i in items if i["system_cost"] is not None]
    S["system_cost"] = {"mean_usd_per_q": sum(sc) / len(sc), "n": len(sc)}
    sk = [t for i in items for t in i["system_in_toks"]]
    S["system_in_tok_per_call"] = {"median": statistics.median(sk), "max": max(sk), "n_calls": len(sk)}
    S["ledger_usd"] = {k: C.spent(k) for k in ("embed", "gen", "judge")}; S["ledger_usd"]["total"] = C.spent()
    (C.HERE / "summary.json").write_text(json.dumps(S, ensure_ascii=False, indent=1), encoding="utf-8")

    sy, bl = M["system"], M["baseline"]
    def f3(d): return f"{d['P']:.3f} / {d['R']:.3f} / {d['F1']:.3f}"
    def line(name, key, lvl): return f"| {name} | {f3(sy[key][lvl])} | {f3(bl[key][lvl])} | {sy[key][lvl]['n']} |"
    jl = lambda src: ", ".join(f"{k}={v}" for k, v in sorted(S.get("judge_labels", {}).get(src, {}).items()))
    jo = lambda src: ", ".join(f"{k}={v}" for k, v in sorted(S.get("judge_oos", {}).get(src, {}).items()))
    jm = S.get("judge_vs_manual", {"agree": "?", "n": "?", "disagreements": []})
    rs, rb = M["system_retrieval"], M["baseline_retrieval"]
    md = f"""# 14. Baseline RAG thường so với hệ thống LegalRAG (bản nháp, tạo tự động từ experiments/BASELINE/summary.json)

Thẻ: [ĐO] = đo thật trong thí nghiệm này hoặc đọc từ đầu ra đã lưu; [ƯT] = ước tính/giả định.

## 1. Câu hỏi và cách làm
Một RAG thường (chunk ký tự cố định, embedding, top-k, một lệnh gọi LLM) kém hệ thống hiện tại bao nhiêu trên cùng 65 câu?
- Baseline B1 [ĐO cấu hình]: cửa sổ trượt 1000 ký tự, gối 200, không tách theo Điều; nhúng baai/bge-m3 qua OpenRouter; top-k = {cfg.get('k')} theo tích vô hướng; không BM25, không chọn văn bản, không mở rộng, không lượt hai; một lệnh gọi {cfg.get('gen_model')} (reasoning low, max_tokens 8000); không cổng từ chối (abstain luôn false). Lý do chọn k: {cfg.get('k_reason') or 'giữ mặc định 12'}.
- Hệ thống: đầu ra đã lưu trong worker/test/m4.json (dev 40, dòng tag=="luna"), experiments/EVAL/retry3_out.jsonl (3 câu chạy lại), experiments/B25/out.jsonl (bộ 25). Gold: data/eval/*.jsonl. Bộ chấm: experiments/EVAL/metrics.py (hàm prf), scripts/eval/score.py.
- 65 câu = 61 có gold + 4 ngoài kho. Số hệ thống được tính lại và khớp 0.934/0.970/0.952 (doc+Điều, gộp) [ĐO].

## 2. Kết quả trích dẫn (Precision / Recall / F1, n câu có gold)
| Mức, bộ | Hệ thống | Baseline B1 | n |
|---|---|---|---|
{line('Văn bản+Điều, gộp 61', 'pooled', 'doc_art')}
{line('Văn bản+Điều, dev 40 (đã dùng để chỉnh hệ thống)', 'dev40', 'doc_art')}
{line('Văn bản+Điều, bộ 25 (báo riêng)', 'b25', 'doc_art')}
{line('Văn bản, gộp 61', 'pooled', 'doc')}
{line('Văn bản, dev 40', 'dev40', 'doc')}
{line('Văn bản, bộ 25', 'b25', 'doc')}

[ĐO] F1 ở bảng = F1 của P,R trung bình. F1 trung bình từng câu (doc+Điều, gộp): hệ thống {sy['pooled']['doc_art']['F1_per_q']:.3f}, baseline {bl['pooled']['doc_art']['F1_per_q']:.3f}.
So cặp theo F1 doc+Điều từng câu: {M['pairwise_f1_doc_art']} [ĐO].
Câu baseline không phân tích được JSON: {len(M['baseline_parse_fail'])}; câu không có trích dẫn: {len(M['baseline_no_citation'])} (tính P=0, R=0) [ĐO].

## 3. Chất lượng câu trả lời theo LLM judge (mù, từng câu)
Judge: {cfg.get('judge_model')} ({cfg.get('judge_model_reason', '')}); 130 mục xáo seed 14; judge chỉ thấy câu hỏi, đáp án mẫu, câu trả lời [ĐO].
- Hệ thống: {jl('system')}
- Baseline: {jl('baseline')}
- 4 câu ngoài kho, nhãn judge: hệ thống {jo('system')}; baseline {jo('baseline')} (baseline không có cổng từ chối; nhãn tu_choi_dung nghĩa là LLM tự nói không có căn cứ).
- Hiệu chuẩn: judge khớp chấm tay (experiments/EVAL/graded.csv) trên câu của hệ thống {jm['agree']}/{jm['n']}. Bất đồng ({len(jm['disagreements'])}):
{chr(10).join(f"  - {d['key']}: judge={d['judge']}, chấm tay={d['manual']}" for d in jm['disagreements']) or '  (không có)'}

## 4. Truy xuất (Recall mức văn bản, trên 61 câu có gold)
| Recall | Hệ thống | Baseline |
|---|---|---|
| @1 | {rs['recall@1_doc']:.3f} | {rb['recall@1_doc']:.3f} |
| @3 | {rs['recall@3_doc']:.3f} | {rb['recall@3_doc']:.3f} |
| @12 | {rs['recall@12_doc']:.3f} | {rb['recall@12_doc']:.3f} |
[ĐO] Baseline xếp hạng chunk (có thể trùng văn bản); hệ thống xếp hạng theo retrieved_refs của chính nó, nên chỉ so tương đối.

## 5. Chi phí và độ trễ
- Chi phí baseline/câu: {S['baseline_cost']['mean_usd_per_q']:.5f} USD [ĐO, usage.cost OpenRouter]; hệ thống/câu: {S['system_cost']['mean_usd_per_q']:.5f} USD [ĐO, từ cost.usd đã lưu, n={S['system_cost']['n']}].
- Độ trễ baseline p50/p95 (embed + gen, chạy cục bộ, không streaming): {S['baseline_latency_ms']['p50']:.0f} / {S['baseline_latency_ms']['p95']:.0f} ms [ĐO]. Không so được với bản deploy (khác mạng, khác streaming).
- in_tok median: baseline {S['baseline_in_tok']['median']:.0f} (max {S['baseline_in_tok']['max']}) [ĐO]; hệ thống mỗi lệnh gọi {S['system_in_tok_per_call']['median']:.0f} (max {S['system_in_tok_per_call']['max']}) [ĐO].
- Tổng chi cả thí nghiệm: {S['ledger_usd']['total']:.3f} USD (embed {S['ledger_usd']['embed']:.3f}, gen {S['ledger_usd']['gen']:.3f}, judge {S['ledger_usd']['judge']:.3f}) [ĐO].

## 6. Hạn chế
- Dev 40 đã được dùng để chỉnh hệ thống nên có lợi cho hệ thống; bộ 25 báo riêng.
- Một LLM judge duy nhất, cùng họ OpenAI với model sinh; hiệu chuẩn chỉ trên câu hệ thống.
- Precision là mức thấp nhất: gold chỉ liệt kê vài mục, trích đúng mục ngoài gold vẫn bị tính sai.
- Độ trễ cục bộ không so được với bản deploy. 65 câu, không có khoảng tin cậy.
- Baseline chỉ chạy một lần (nhiệt độ mặc định của model, reasoning low), chưa đo độ biến thiên.

## 7. Nguồn
- Code và số liệu: experiments/BASELINE/ (chunks.jsonl, pred_baseline.jsonl, metrics.json, judge_out.jsonl, summary.json, cost_ledger.jsonl, config.json).
- Đầu ra hệ thống: worker/test/m4.json, experiments/EVAL/retry3_out.jsonl, experiments/B25/out.jsonl; chấm tay: experiments/EVAL/graded.csv; bộ chấm: experiments/EVAL/metrics.py, scripts/eval/score.py.
- BGE M3-Embedding, arXiv:2402.03216. Retrieval-Augmented Generation (Lewis et al.), arXiv:2005.11401.
"""
    (C.ROOT / "docs" / "research" / "14_baseline_plain_rag.md").write_text(md, encoding="utf-8")
    p, b = sy["pooled"]["doc_art"], bl["pooled"]["doc_art"]
    print("-> summary.json; docs/research/14_baseline_plain_rag.md")
    print(f"Gợi ý dòng RESULTS_LOG: 14 baseline RAG thường (B1, k={cfg.get('k')}, luna) vs hệ thống, 65 câu: doc+Điều P/R/F1 gộp baseline {b['P']:.3f}/{b['R']:.3f}/{b['F1']:.3f} vs hệ thống {p['P']:.3f}/{p['R']:.3f}/{p['F1']:.3f} [ĐO]; chi phí/câu {S['baseline_cost']['mean_usd_per_q']:.5f} USD; chi thí nghiệm {S['ledger_usd']['total']:.2f} USD. Chi tiết: docs/research/14_baseline_plain_rag.md")


if __name__ == "__main__":
    main()
