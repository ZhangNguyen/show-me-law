# Debate 3, vòng 1: bên A (đề xuất và cài cải tiến cho M2)

Ngày: 2026-11-29.

Ràng buộc đã giữ:
- Không đọc `C:\AI\RAG` hay 04, không dùng OpenRouter, 0 USD.
- Code ở `C:\LegalRAG\experiments\H\`, với `--tag e06d3*`.
- Rubric giữ nguyên như 06 §2; embedding qwen3-0.6b (bản Workers AI, chạy local qua Ollama).
- Model sinh câu trả lời: `gpt-6-luna`. **Judge: `gpt-6.1-sol`**.

Ký hiệu: **[ĐO]** là chạy thật; **[ƯT]** là ước tính theo công thức của 06 §2.2–2.3.

## 0. Mốc so sánh: M2 r3 chấm lại bằng judge sol [ĐO]

| | A | B | R@10 | U (unans / từ chối nhầm) | J | Perf | USD/câu | Cost | T p50/p90 | Time | **Tổng** |
|---|---|---|---|---|---|---|---|---|---|---|---|
| dev (luna judge, 06) | 0,925 | 0,877 | 0,965 | 1,00 / 0,032 | 0,926 | 9,31 | 0,00206 | 7,91 | 3,55/4,58 | 7,93 | 8,62 |
| **dev (sol)** | 0,925 | 0,877 | 0,965 | 1,00 / 0,032 | 0,916 | 9,27 | 0,00206 | 7,91 | 3,55/4,58 | 7,93 | **8,60** |
| **holdout (sol)** | 0,835 | 0,729 | 0,914 | 0,75 / 0,067 | 0,850 | 8,33 | 0,00219 | 7,74 | 3,83/5,17 | 7,50 | **7,98** |

Đổi judge sang sol làm J dev giảm 0,010 và J holdout tăng 0,033. Mốc cần vượt là **holdout 7,98**.

(Lưu ý quy trình: lần chạy judge sol đầu tiên trả về kết quả cache của luna, do `llm.call` chưa đưa tên model vào khóa cache. Đã sửa ở `llm.py`. Các số ở bảng trên là của sol thật: cache mới, khoảng 1 phút cho 2 file.)

## 1. Chẩn đoán: vì sao dev 8,60 nhưng holdout 7,98 (−0,62)

Tách theo thành phần. Đóng góp vào Tổng = trọng số × chênh lệch; Perf đã nhân 10 rồi × 0,5. [ĐO, tính từ bảng trên]

| Thành phần | dev → holdout | Đóng góp vào −0,62 |
|---|---|---|
| A (doc+Điều cov) | 0,925 → 0,835 | −0,11 |
| B (+Khoản) | 0,877 → 0,729 | −0,11 |
| R@10 | 0,965 → 0,914 | −0,03 |
| U | 0,984 → 0,842 (1 unanswerable bị trả lời; 2/30 câu có đáp án bị từ chối nhầm) | −0,11 |
| J | 0,916 → 0,850 | −0,12 |
| Cost | 7,91 → 7,74 (0,00206 → 0,00219 USD) | −0,04 |
| Time | 7,93 → 7,50 (token ra holdout trung bình 253 so với 197 ở dev) | −0,11 |

Kết luận:
- Phần tụt chủ yếu nằm ở Perf (khoảng −0,47), trải đều trên A/B/U/J. Đây là các câu khó hơn (multi_doc, bảng), không có một lỗi đơn lẻ nào.
- Phần Perf của holdout không được phép tune trực tiếp. Đòn bẩy sạch duy nhất là **Cost và Time**: chúng cải thiện đồng đều trên mọi tập.

Cấu trúc chi phí của M2 r3 trên dev [ĐO token, ƯT USD]:
- Token vào trung bình 7,3k (p90 13,4k), chiếm 0,00182/0,00212 USD, tức **86% chi phí**.
- Token ra trung bình 197, tương đương khoảng 1,1 s trong 3,5 s p50.

Hệ quả:
- Cắt ngữ cảnh là đòn bẩy lớn nhất cho Cost: −1k token vào ≈ −0,00025 USD.
- Rút gọn output là đòn bẩy lớn nhất cho Time: −50 token ra ≈ −0,28 s.

## 2. Ba cải tiến đề xuất (đều xuất phát từ dev)

| # | Cải tiến | Lý do / bằng chứng dev | Nhiễm holdout? |
|---|---|---|---|
| **I1** | **Ngân sách ngữ cảnh không làm mất độ đủ** (cấu hình C1): header 1500→800, Điều hiệu lực/ban hành 2500→1500, slice không kèm slice kề (`SL_NB` 1→0, cap 1500), văn bản phụ chỉ lấy top-1 Điều (`TOPN` 2→1), 2 slice/văn bản (`PICK_SL` 3→2). | Quét 0 LLM trên dev (`d3_budget.py` → `runs/d3_budget.json`). Đo độ đủ ngữ cảnh = mọi đoạn `source_excerpt` gold có trong context. Từng nút đều **giữ 94/95** (bằng r3). Các nút làm mất câu đã bị loại: `UNIT_CAP` 6000→3000/4000 mất 1 câu; B3 mất 2 câu. | Không. Chọn bằng độ đủ trên dev; không xem câu holdout nào. |
| **I2** | **Output gọn**: answer ≤60 từ, quote 5–25 từ liên tục, bỏ trường `clause` (Khoản lấy từ node theo r1). | Chẩn đoán §1: token ra là phần lớn nhất của wall-clock biến thiên. Dev: 197 token ra trung bình. | Không (dựa trên số tổng). |
| **I3** | **Phủ trích dẫn**: mỗi văn bản/Điều/Khoản mà answer dùng (kể cả Điều hiệu lực) phải có ≥1 claim. | Lỗi dev cx_md_01/02/05/06, valid_006, valid_020: answer dùng văn bản thứ 2 hoặc Điều hiệu lực nhưng không claim. | **Có thể nhiễm một phần**: ở vòng cuối của 06 tôi đã thấy ho_vr_01..03 có cùng triệu chứng. Theo luật, nếu I3 vào cấu hình cuối thì báo holdout cả có và không có I3. |

Ba thay đổi hạ tầng (không phải cải tiến phương pháp, không đổi kết quả mong đợi):
- `llm.py`: khóa cache tính theo model.
- `llm.py`: đóng file handle khi merge cache, có retry `os.replace`. Lỗi cũ: WinError 5 làm `valid_001` của d3b lần 1 bị lỗi; đã chạy lại.
- `judge.py`/`rubric.py`: đọc `*.judge_sol.json`.

## 3. Kết quả dev [ĐO; Cost/Time ƯT]

Judge sol. Token ra là số ĐO từ output luna (ký tự/3).

| Tag | Thay đổi | A | B | U (nhầm) | J | Perf | USD/câu | Cost | T p50/p90 | Time | **Tổng** | token vào p50 / ra TB | claim/câu |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| e06r3 | mốc | 0,925 | 0,877 | 0,032 | 0,916 | 9,27 | 0,00206 | 7,91 | 3,55/4,58 | 7,93 | 8,60 | 6,4k / 197 | 1,90 |
| e06d3a | I1 | 0,939 | 0,905 | 0,021 | 0,932 | **9,41** | 0,00171 | 8,45 | 3,41/4,60 | 7,99 | 8,82 | 5,0k / 197 | 1,88 |
| e06d3c | I1+I2 | 0,902 | 0,853 | 0,042 | 0,921 | 9,19 | 0,00167 | 8,52 | 3,34/4,02 | 8,32 | 8,80 | 5,0k / 165 | 1,79 |
| **e06d3b** | **I1+I2+I3** | 0,929 | 0,875 | 0,032 | 0,937 | 9,35 | 0,00167 | 8,52 | 3,29/4,01 | 8,35 | **8,90** | 5,0k / 156 | 1,76 |

Đọc kết quả:
- **I1 không làm giảm Perf** (+0,14, trong nhiễu) và cắt 21% token vào, đúng như quét 0 LLM dự báo. Cost +0,54.
- **I2 đổi chất lượng lấy tốc độ:** Time +0,33 nhưng A −0,04 và B −0,05. Quote ngắn hơn nên ít claim hơn (1,88 → 1,79), làm hụt Điều thứ hai.
- **I3 bù lại phần hụt của I2:** A +0,027, B +0,022 so với d3c. Nhưng số claim/câu không tăng (1,76). Hiệu ứng nhỏ, nằm trong nhiễu dev (1 câu ≈ 0,01 A).
- Dev chọn **d3b**. Chênh so với d3a chỉ +0,08, cũng nằm trong nhiễu.

## 4. Holdout (chỉ đọc số tổng hợp; vì I3 có thể nhiễm, chạy cả có và không có I3)

| Tag | A | B | U_unans / nhầm | J | Perf | USD/câu | Cost | T p50/p90 | Time | **Tổng** |
|---|---|---|---|---|---|---|---|---|---|---|
| e06r3 (mốc, sol) | 0,835 | 0,729 | 0,75 / 0,067 | 0,850 | 8,33 | 0,00219 | 7,74 | 3,83/5,17 | 7,50 | 7,98 |
| e06d3c (I1+I2, **không I3**) | 0,763 | 0,677 | 0,75 / 0,100 | 0,750 | 7,70 | 0,00163 | 8,59 | 3,30/4,30 | 8,20 | **8,05** |
| **e06d3b (I1+I2+I3)** | 0,804 | 0,718 | 0,75 / 0,067 | 0,833 | 8,18 | 0,00163 | 8,59 | 3,46/4,05 | 8,24 | **8,30** |

## 5. Tự phản biện (để bên B tấn công)

1. **Mốc ≥8 đạt được nhờ Cost/Time, mà Cost/Time là [ƯT].** Perf holdout thực ra *giảm* (8,33 → 8,18 với I3; 7,70 không có I3). Phần tăng đến từ:
   - Cost: +0,85, do giá niêm yết × token ước theo ký tự/3;
   - Time: +0,74, do mô hình wall-clock khớp từ 128 lời gọi flash-lite.
   
   Hai thành phần này đáng tin về **hướng** (ít token hơn thì rẻ và nhanh hơn), nhưng độ lớn chưa đo trên prod.
2. **Không có I3 thì holdout chỉ 8,05**, sát ngưỡng. Với n=30, 1 câu ≈ 0,05 Tổng. Cả 8,05 và 8,30 đều nằm trong khoảng nhiễu ±0,15 quanh 8.
3. **I2 làm Perf giảm trên cả hai tập.** Nếu bỏ I2 (chỉ dùng I1, tức d3a) thì Perf dev tốt nhất (9,41). Holdout của d3a **chưa chạy**, vì đã chỉ định trước một cấu hình cuối theo dev. Tôi đề nghị bên B/orchestrator cho phép chạy d3a holdout để tách I2.
4. Luna (bộ sinh) mạnh hơn flash-lite (prod). Câu trả lời ngắn có thể làm flash-lite mất ý nhiều hơn luna.
5. Không đụng U: câu ho_un_04 (đã xem ở 06) **cố ý không sửa** để tránh nhiễm holdout.

## File
`C:\LegalRAG\experiments\H\`:
- `d3_budget.py`, `runs/d3_budget.json`: quét ngân sách, 0 LLM.
- `h_core.py`: thêm nút `UNIT_CAP, SHORT, SHORT2, HEADER_CAP, SPECIAL_CAP, SLICE_CAP, SL_NB, MAXDOCS, PROMPT (v2 = I2+I3, v3 = I2)`. Giá trị mặc định tái lập r3: 0/99 câu lệch số ký tự ngữ cảnh.
- `runs/e06d3{a,b,c}_M2_dev.jsonl` + `.judge_sol.json`.
- `llm.py`, `judge.py`, `rubric.py` (judge sol).
