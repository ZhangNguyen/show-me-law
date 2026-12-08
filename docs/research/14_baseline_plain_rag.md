# 14. Baseline RAG thường so với hệ thống LegalRAG (bản nháp, tạo tự động từ experiments/BASELINE/summary.json)

Thẻ: [ĐO] = đo thật trong thí nghiệm này hoặc đọc từ đầu ra đã lưu; [ƯT] = ước tính/giả định.

## 1. Câu hỏi và cách làm
Một RAG thường (chunk ký tự cố định, embedding, top-k, một lệnh gọi LLM) kém hệ thống hiện tại bao nhiêu trên cùng 65 câu?
- Baseline B1 [ĐO cấu hình]: cửa sổ trượt 1000 ký tự, gối 200, không tách theo Điều; nhúng baai/bge-m3 qua OpenRouter; top-k = 12 theo tích vô hướng; không BM25, không chọn văn bản, không mở rộng, không lượt hai; một lệnh gọi openai/gpt-6-luna (reasoning low, max_tokens 8000); không cổng từ chối (abstain luôn false). Lý do chọn k: giữ mặc định 12.
- Hệ thống: đầu ra đã lưu trong worker/test/m4.json (dev 40, dòng tag=="luna"), experiments/EVAL/retry3_out.jsonl (3 câu chạy lại), experiments/B25/out.jsonl (bộ 25). Gold: data/eval/*.jsonl. Bộ chấm: experiments/EVAL/metrics.py (hàm prf), scripts/eval/score.py.
- 65 câu = 61 có gold + 4 ngoài kho. Số hệ thống được tính lại và khớp 0.934/0.970/0.952 (doc+Điều, gộp) [ĐO].

## 2. Kết quả trích dẫn (Precision / Recall / F1, n câu có gold)
| Mức, bộ | Hệ thống | Baseline B1 | n |
|---|---|---|---|
| Văn bản+Điều, gộp 61 | 0.934 / 0.970 / 0.952 | 0.609 / 0.634 / 0.621 | 61 |
| Văn bản+Điều, dev 40 (đã dùng để chỉnh hệ thống) | 0.917 / 0.949 / 0.933 | 0.630 / 0.657 / 0.643 | 36 |
| Văn bản+Điều, bộ 25 (báo riêng) | 0.960 / 1.000 / 0.980 | 0.580 / 0.600 / 0.590 | 25 |
| Văn bản, gộp 61 | 1.000 / 1.000 / 1.000 | 0.902 / 0.904 / 0.903 | 61 |
| Văn bản, dev 40 | 1.000 / 1.000 / 1.000 | 0.917 / 0.921 / 0.919 | 36 |
| Văn bản, bộ 25 | 1.000 / 1.000 / 1.000 | 0.880 / 0.880 / 0.880 | 25 |

[ĐO] F1 ở bảng = F1 của P,R trung bình. F1 trung bình từng câu (doc+Điều, gộp): hệ thống 0.942, baseline 0.616.
So cặp theo F1 doc+Điều từng câu: {'baseline_better': 2, 'system_better': 25, 'tie': 34} [ĐO].
Câu baseline không phân tích được JSON: 6; câu không có trích dẫn: 7 (tính P=0, R=0) [ĐO].

## 3. Chất lượng câu trả lời theo LLM judge (mù, từng câu)
Judge: claude-opus-5-5 (subagent, chấm mù) (OpenRouter trả 402 (hết credit) khi chạy gpt-6.1-sol; thay bằng Claude Opus 5.5 chấm mù trên judge_blind.jsonl (chỉ item, question, ground_truth, answer), cùng prompt nhãn); 130 mục xáo seed 14; judge chỉ thấy câu hỏi, đáp án mẫu, câu trả lời [ĐO].
- Hệ thống: dung_du=60, thieu_y=1, tu_choi_dung=4
- Baseline: dung_du=51, sai=1, thieu_y=8, tra_loi_bia=2, tu_choi_dung=2, tu_choi_nham=1
- 4 câu ngoài kho, nhãn judge: hệ thống tu_choi_dung=4; baseline tra_loi_bia=2, tu_choi_dung=2 (baseline không có cổng từ chối; nhãn tu_choi_dung nghĩa là LLM tự nói không có căn cứ).
- Hiệu chuẩn: judge khớp chấm tay (experiments/EVAL/graded.csv) trên câu của hệ thống 64/65. Bất đồng (1):
  - legal_benchmark_complex/cx_md_03: judge=dung_du, chấm tay=thiếu ý

## 4. Truy xuất (Recall mức văn bản, trên 61 câu có gold)
| Recall | Hệ thống | Baseline |
|---|---|---|
| @1 | 0.948 | 0.899 |
| @3 | 0.962 | 0.970 |
| @12 | 1.000 | 0.978 |
[ĐO] Baseline xếp hạng chunk (có thể trùng văn bản); hệ thống xếp hạng theo retrieved_refs của chính nó, nên chỉ so tương đối.

## 5. Chi phí và độ trễ
- Chi phí baseline/câu: 0.00061 USD [ĐO, usage.cost OpenRouter]; hệ thống/câu: 0.00126 USD [ĐO, từ cost.usd đã lưu, n=65].
- Độ trễ baseline p50/p95 (embed + gen, chạy cục bộ, không streaming): 2618 / 4528 ms [ĐO]. Không so được với bản deploy (khác mạng, khác streaming).
- in_tok median: baseline 4055 (max 5237) [ĐO]; hệ thống mỗi lệnh gọi 5468 (max 22811) [ĐO].
- Tổng chi cả thí nghiệm: 0.053 USD (embed 0.013, gen 0.040, judge 0.000) [ĐO].

## 6. Hạn chế
- Dev 40 đã được dùng để chỉnh hệ thống nên có lợi cho hệ thống; bộ 25 báo riêng.
- Một LLM judge duy nhất (Claude Opus 5.5, khác họ với model sinh GPT-6 Luna), không có người rà. Chấm tay gốc (graded.csv) cũng do Claude thực hiện, nên tỉ lệ khớp 64/65 có thể cao một phần vì cùng họ model; hiệu chuẩn chỉ trên câu hệ thống.
- Judge dự kiến (openai/gpt-6.1-sol qua OpenRouter) không chạy được vì tài khoản hết credit (HTTP 402); đã thay bằng subagent Claude chấm mù trên judge_blind.jsonl, cùng bộ nhãn và định nghĩa [ĐO].
- Baseline có 6 câu LLM trả văn bản thay vì JSON (4 câu có gold) nên mất trích dẫn. Phân tích độ nhạy, bỏ 4 câu đó (n=57): baseline văn bản+Điều P/R/F1 0.652 / 0.678 / 0.665, hệ thống trên cùng 57 câu 0.939 / 0.977 / 0.957 [ĐO]. Khoảng cách vẫn giữ.
- Ngân sách ngữ cảnh khác nhau: in_tok median baseline 4055 so với hệ thống 5468; không chạy bước chỉnh k (giữ k=12), nên baseline nhận ít ngữ cảnh hơn [ĐO]. Biến thể B2 (gắn nhãn Điều vào chunk) chưa chạy.
- Chi phí mỗi câu của hệ thống (0.00126 USD) cao hơn baseline (0.00061 USD) [ĐO].
- Precision là mức thấp nhất: gold chỉ liệt kê vài mục, trích đúng mục ngoài gold vẫn bị tính sai.
- Độ trễ cục bộ không so được với bản deploy. 65 câu, không có khoảng tin cậy.
- Baseline chỉ chạy một lần (nhiệt độ mặc định của model, reasoning low), chưa đo độ biến thiên.

## 7. Nguồn
- Code và số liệu: experiments/BASELINE/ (chunks.jsonl, pred_baseline.jsonl, metrics.json, judge_out.jsonl, summary.json, cost_ledger.jsonl, config.json).
- Đầu ra hệ thống: worker/test/m4.json, experiments/EVAL/retry3_out.jsonl, experiments/B25/out.jsonl; chấm tay: experiments/EVAL/graded.csv; bộ chấm: experiments/EVAL/metrics.py, scripts/eval/score.py.
- BGE M3-Embedding, arXiv:2402.03216. Retrieval-Augmented Generation (Lewis et al.), arXiv:2005.11401.
