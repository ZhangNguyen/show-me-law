# Debate 3, vòng 3 (cuối): bên A chấm trên holdout2

Ngày 2026-11-29/30.
- Bộ sinh: `gpt-6-luna`. Judge: `gpt-6.1-sol`. Embedding: qwen3-0.6b (bản Workers AI, chạy local qua Ollama). 0 USD, không dùng OpenRouter.
- Rubric: 06 §2, cộng R1–R4 lấy từ B_round2.
- Ký hiệu: **[ĐO]** = đo thật; **[ƯT]** = ước tính.

## 1. Đóng băng trước khi mở holdout2

Ba cấu hình được ghi vào `experiments/H/runs/FROZEN_round3.json` lúc 23:43, trước khi chạy dòng holdout2 nào:

| Tên | Tag | Cấu hình |
|---|---|---|
| r3+v3 (mốc) | `e06base` | `EMB 06b, S1 0,40/0,57, VERIFY v3, PARSE v2, QUOTE v2, UNITS dense` |
| M2-A-final | `e06final` | mốc + I1 (`HEADER_CAP 800, SPECIAL_CAP 1500, SL_NB 0, SLICE_CAP 1500, TOPN 1, PICK_SL 2`) + `PROMPT v2` (I2+I3) |
| M2-A-final+C1 | `e06finalc1` | M2-A-final + `CHECKLIST` (C1 của bên B) |

sha256 (12 ký tự đầu):
- `h_core.py` a869dc731634
- `llm.py` 888a567b43e1
- `judge.py` 9dfedf944023
- `rubric.py` ef52f7ba0c81
- `protocol.py` adae59dcc622 (copy nguyên từ H2, chỉ sửa docstring)
- `suff.py` d216a4dd8a1e

`run_round3.sh` và `resume_round3.sh` đều chạy `freeze.py --round3 --check` trước, và cả hai lần đều PASS.

**Cổng C1:**
- `subquestions`/`ASK` được chép nguyên từ `H2/h_core.py`. Phần thêm duy nhất: khi đi cùng I2 thì giới hạn 60 từ tính cho từng vế (B gợi ý ở B_round2 §4). Self-check trong `test_h.py`: câu một vế giữ nguyên prompt.
- C1 thêm vào sau lần đóng băng vòng 2, mặc định tắt. Kiểm tương đương: chạy M2-A-final dev từ cache bằng code mới (`e06eqchk`) cho output trùng 99/99 câu với `e06v3b_n0` (answer, cited_refs, abstain, độ dài prompt).
- Dev sanity cho C1 (1 mẫu, **không chỉnh tham số theo kết quả này**): Perf 9,38 → 9,44, Total 8,93 → 8,94.

## 2. Giao thức
- Mỗi cấu hình chạy 2 mẫu (NONCE 0/1). Judge sol.
- So cặp từng câu bằng `protocol.py` của B (copy sang H để import đúng code H). `t_det` đo lại đơn luồng, lấy min của 3 lần, trong cùng tiến trình.
- R1: chỉ cộng phần tăng Cost/Time khi ΔPerf ≥ −2SE so với mốc; nếu không, dùng Cost/Time của mốc. Đó là cột "Total-sửa".
- R3: độ đủ ngữ cảnh (`suff.py`) báo cạnh R@10.
- Chỉ đọc số tổng hợp và số theo nhóm. Không đọc lỗi từng câu, không chỉnh gì sau khi thấy holdout2.

**Sự cố:** codex chạm giới hạn sử dụng ở lượt `e06final_s1`. 4/40 câu lỗi "usage limit", hạn mức reset lúc 00:57. Tôi dừng script và chạy lại sau 00:59 bằng `resume_round3.sh`: 36 câu còn lại lấy từ cache (cùng prompt), 4 câu được gọi lại, rồi mới chạy `finalc1_s1` và judge. Không có file nào được chấm khi còn bản ghi lỗi (script kiểm `"error"`).

## 3. Kết quả holdout2

Holdout2 có 40 câu: 36 câu có đáp án, 4 câu không có đáp án (unanswerable). Mỗi cấu hình chạy 2 mẫu. Nguồn số: `experiments/H/runs/round3.json` (`round3.py`, gọi `protocol.py` + `rubric.py`); độ đủ ngữ cảnh lấy từ `runs/round3_suff_*.json`.

### 3.1 Tổng hợp

| | r3+v3 (mốc) | M2-A-final | M2-A-final+C1 |
|---|---|---|---|
| A (doc+Điều) [ĐO] | 0,756 | 0,746 | 0,756 |
| B (+Khoản) [ĐO] | 0,722 | 0,704 | 0,712 |
| R@10 [ĐO] | 0,894 | 0,894 | 0,894 |
| **Độ đủ ngữ cảnh (R3)** [ĐO] | **28/36** | **27/36** | 27/36 (ngữ cảnh giống M2-A-final) |
| U: từ chối đúng / từ chối nhầm [ĐO] | 1,00 / 0,111 | 1,00 / 0,125 | 1,00 / 0,125 |
| J (sol) [ĐO] | 0,771 | 0,764 | 0,750 |
| **Perf** [ĐO] | 7,98 | 7,89 | 7,88 |
| USD/câu → **Cost** [ƯT] | 0,0020 → 7,41 | 0,0016 → 8,13 | → 8,10 |
| T p50/p90 → **Time** [ƯT; phần output theo độ dài output luna, R4] | 3,70/4,85 → 7,82 | 3,38/4,26 → 8,28 | 3,38/3,99 → 8,37 |
| `t_det` p50, đo lại đơn luồng [ĐO] | 20,5 ms | 20,7 ms | 20,9 ms |
| **Total gốc** (2 mẫu) | **7,80** (7,81 / 7,79) | **8,05** (7,98 / 8,11) | **8,06** (8,00 / 8,12) |
| SE của Total tuyệt đối (theo câu) | ±0,22 | ±0,23 | ±0,23 |
| R1 (ΔPerf ≥ −2SE?) | — | đạt | đạt |
| **Total-sửa** | 7,80 | **8,05** | **8,06** |

### 3.2 So cặp với mốc (`protocol.py`)

| | ΔPerf ± SE | ΔTotal ± SE | Phần ΔTotal đến từ Cost+Time | Số câu có đáp án bị đổi |
|---|---|---|---|---|
| M2-A-final − mốc | −0,09 ± 0,16 (**hòa**) | **+0,25 ± 0,08 (tốt hơn)** | +0,30 | 9 |
| M2-A-final+C1 − mốc | −0,10 ± 0,16 (hòa) | +0,26 ± 0,08 (tốt hơn) | +0,31 | 10 |
| +C1 − M2-A-final | −0,01 ± 0,08 | +0,01 ± 0,04 (**hòa**) | +0,02 | 7 |

### 3.3 Theo nhóm câu (A / J, trung bình 2 mẫu)

| Nhóm (n) | mốc | M2-A-final | +C1 |
|---|---|---|---|
| paraphrase (12) | 0,92 / 0,79 | 0,88 / 0,73 | 0,88 / 0,73 |
| validity_reasoning (8) | 0,83 / 0,97 | 0,83 / 0,97 | 0,83 / 0,97 |
| multi_doc (6) | 0,58 / 0,58 | 0,58 / 0,58 | 0,67 / 0,58 |
| table_appendix (5) | 0,60 / 1,00 | 0,60 / 1,00 | 0,60 / 1,00 |
| multi_hop (5) | 0,61 / 0,40 | 0,63 / 0,50 | 0,61 / 0,40 |
| unanswerable (4, từ chối đúng) | 1,00 | 1,00 | 1,00 |

Độ đủ ngữ cảnh theo nhóm (mốc → M2-A-final):
- paraphrase 11/12 → 10/12
- validity 6/8 → 6/8
- multi_doc 4/6 → 4/6
- table 5/5 → 5/5
- multi_hop 2/5 → 2/5

## 4. Kết luận

1. **Total gốc và Total-sửa của M2 trên holdout2 bằng nhau: 8,05 (M2-A-final) và 8,06 (+C1).** R1 đạt vì ΔPerf = −0,09 ± 0,16 nằm trong vùng hòa. Ngưỡng 8 đạt **theo ước lượng điểm, nhưng không chắc chắn**:
   - Cận dưới Total − 2SE (tuyệt đối) ≈ 7,6.
   - Một mẫu của M2-A-final cho 7,98.
   - Phần chắc chắn là **hiệu cặp so với mốc: +0,25 ± 0,08**. Hiệu này đến hoàn toàn từ Cost/Time [ƯT]; Perf không đổi (hòa).
2. **Mốc r3+v3 thì không đạt 8 (7,80).** Như vậy M2 chỉ vượt ngưỡng nhờ cắt token: I1 giảm 21% token vào, I2 giảm khoảng 20% token ra.
3. **C1 không có tác dụng đo được** (+0,01 ± 0,04 Total, −0,01 ± 0,08 Perf). Dev cũng cho kết quả hòa như vậy.
4. **Nút thắt thật trên dữ liệu mới là ngữ cảnh, không phải khâu sinh:**
   - Độ đủ ngữ cảnh holdout2 chỉ 27–28/36 (75–78%), so với 94/95 trên dev.
   - multi_hop đạt 2/5, multi_doc 4/6. J của multi_hop chỉ 0,4–0,5.
   - Mọi tinh chỉnh ở debate 3 (I1–I3, B1, C1) đều nằm sau tầng retrieval nên không chạm tới phần này.
   - I1 làm mất 1 câu đủ ngữ cảnh (paraphrase 11 → 10). Điều này khớp với việc I1 làm mất 1/95 khi cắt mạnh trên dev, nhưng ở mức C1 thì trên dev không thấy.

**Khuyến nghị: M2-A-final, không kèm C1.** Lý do: C1 thêm prompt động mà không có lợi đo được trên cả dev lẫn holdout2.
- Khi báo cáo, phải ghi rõ: "≥8 nhờ Cost/Time ước tính; Perf ngang mốc (≈7,9); khoảng tin cậy chạm 7,6".
- Việc tiếp theo có giá trị nhất là tăng độ đủ ngữ cảnh cho multi_hop/multi_doc trên dữ liệu chưa thấy, tức mở rộng Điều dẫn chiếu và văn bản liên kết. Hướng này phải được thiết kế từ dev, **không** từ holdout2.

## 5. Hạn chế / tự phản biện
- Chỉ có 2 mẫu cho mỗi cấu hình (orchestrator yêu cầu 2; protocol cảnh báo nên dùng ≥3). SE lấy mẫu vì vậy có thể bị ước thấp.
- 4 câu unanswerable đều được từ chối đúng ở cả 3 cấu hình. Holdout2 không giúp phân biệt các cấu hình ở thành phần U.
- Time vẫn phụ thuộc vào độ dài output của luna (R4) và mô hình wall-clock của flash-lite. Cost dùng quy ước token = ký tự/3; theo đo của B, quy ước này ước thấp khoảng 6%, áp đều cho cả 3 cấu hình.
- `round3.py` và `suff.py` là script phân tích, viết sau khi đóng băng. Chúng không đổi pipeline: `suff.py` nằm trong danh sách đóng băng, `round3.py` chỉ đọc file.
- Tôi đã thấy số theo nhóm của holdout2. Theo luật, không có thay đổi nào được làm sau đó.

## File (`C:\LegalRAG\experiments\H\`)
- `freeze.py`, `runs/FROZEN_round3.json`: bản đóng băng vòng 3. `runs/FROZEN_candidate_round2.json`: bản đóng băng vòng 2, giữ lại để đối chiếu.
- `run_round3.sh`, `resume_round3.sh`, `runs/round3_stdout.txt`, `runs/round3_resume_stdout.txt`.
- `protocol.py` (copy từ H2), `round3.py` → `runs/round3.json`, `runs/round3_report.txt`.
- `suff.py` → `runs/round3_suff_base.json`, `runs/round3_suff_final.json`.
- `runs/e06{base,final,finalc1}_s{0,1}_M2_holdout2.jsonl` + `.judge_sol.json`.
- `runs/e06eqchk_M2_dev.jsonl` (kiểm tương đương), `runs/e06c1chk_M2_dev.jsonl` (+ judge; dev sanity cho C1).
- `h_core.py` (C1 cổng từ H2, cờ `CHECKLIST`), `test_h.py` (thêm self-check cho C1).
