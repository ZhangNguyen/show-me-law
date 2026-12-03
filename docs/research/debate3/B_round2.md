# Debate 3, vòng 2: bên B

Ngày: 2026-11-29. Không đọc `C:\AI\RAG`, `04_method_debate.md` hay `holdout2_blind.jsonl`. 0 lời gọi OpenRouter. Code: `C:\LegalRAG\experiments\H2\`. File của bên A trong `experiments\H\` chỉ được **đọc** (không ghi).
Ký hiệu: **[ĐO]** đo thật; **[ƯT]** ước tính theo rubric 06 §2.2–2.3.
Judge: `gpt-6.1-sol`. "±" là SE của hiệu cặp từng câu, tính bằng `protocol.py` (§2). "Hòa" nghĩa là |Δ| ≤ 2 SE.

## 1. (a) Soi I1/I2/I3 của bên A

### 1.1 Dev: so cặp từng câu, 1 mẫu mỗi cấu hình [ĐO Perf; ƯT Cost/Time]

| So sánh | ΔPerf | ΔTotal | Phần ΔTotal đến từ Cost+Time | Kết luận |
|---|---|---|---|---|
| I1 (d3a) vs r3 | +0,14 ± 0,10 | +0,22 ± 0,05 | +0,15 | Hòa về Perf. Lợi thật nằm ở token vào (−21%) |
| **I2 riêng** (d3c vs d3a) | **−0,22 ± 0,14** | −0,01 | +0,10 | Perf giảm 1,6 SE và Total không tăng. **I2 không có lợi** |
| I3 (d3b vs d3c) | +0,16 | +0,10 | +0,01 | I3 chỉ bù lại phần I2 làm mất |
| I1+I2+I3 (d3b) vs I1 (d3a) | −0,06 ± 0,06 | +0,08 ± 0,03 | +0,11 | Toàn bộ phần tăng là Cost/Time [ƯT] |

Đặc điểm câu trả lời trên dev [ĐO]:

| Run | Số từ answer p50 | Precision trích dẫn doc+Điều | Số Điều trích/câu | J/A multi_doc | J/A multi_hop | J/A no_doc_number |
|---|---|---|---|---|---|---|
| r3 | 40,5 | 0,951 | 1,43 | 0,75/0,69 | 0,92/1,00 | 0,89/0,90 |
| d3a (I1) | 42 | 0,973 | 1,39 | 0,83/0,75 | 0,92/1,00 | 0,90/0,93 |
| d3c (I1+I2) | 33 | 0,950 | 1,43 | 0,92/0,75 | 0,92/1,00 | 0,87/**0,85** |
| d3b (I1+I2+I3) | 35 | 0,973 | 1,38 | 0,92/0,71 | 0,92/**0,89** | 0,90/0,93 |

- **I2 không làm mất ý (J gần như giữ), mà làm mất nhãn (A).** Quote ngắn 5–25 từ dễ trùng nhiều node trong cây. `verify2` của H lại lấy node *đầu tiên* chứa quote, đúng bug K5 ở vòng 1.
  - Kiểm bằng cách chấm lại output cache của bên A với verify v3 của tôi (`rescore_a.py`, 0 LLM).
  - A của d3c tăng 0,902 → 0,912, của d3b tăng 0,929 → 0,936; d3a và r3 gần như không đổi.
  - Như vậy v3 gỡ được khoảng 1/4 phần A mà I2 làm mất. Phần còn lại là do ít claim hơn.
- **I3 không "ăn điểm" nhờ score.py thiếu precision.** Precision giữ ở 0,97 và số Điều trích/câu không tăng. Nghi ngờ "I3 tăng A bằng cách trích tràn lan" là **không đúng** trên dev. Tuy vậy, I3 vẫn có thể nhiễm holdout cũ, như bên A đã tự nhận.

### 1.2 Holdout cũ: hiệu cặp tổng hợp trên file của A, chỉ đọc số gộp [ĐO Perf; ƯT Cost/Time]

| So sánh | ΔPerf | ΔTotal | Phần ΔTotal đến từ Cost+Time |
|---|---|---|---|
| d3c (I1+I2) vs r3 | **−0,64 ± 0,32** (−2,0 SE) | +0,07 ± 0,16 | +0,39 |
| d3b (I1+I2+I3) vs r3 | −0,15 ± 0,17 | +0,32 ± 0,08 | +0,40 |

**Rubric có thưởng sai không?** Có, ở d3c: cấu hình mất khoảng 0,64 Perf, tương đương khoảng 6 câu trả lời đúng trên 30, mà Tổng vẫn **tăng**. Nguyên nhân là 0,5 trọng số dành cho Cost/Time, vốn là [ƯT]:
- Cắt 21% token vào cho Cost +0,54, ngang với +0,27 Perf.
- Thành phần Time dùng độ dài output của **luna**. Không có số đo nào cho thấy flash-lite sẽ rút ngắn output theo đúng tỉ lệ đó.

Thứ tự ưu tiên trong CLAUDE.md là "trích đúng" trước, "nhanh" sau. Rubric hiện cho phép đổi ngược hai thứ này.

### 1.3 Đề xuất sửa rubric (áp dụng cho vòng 3, holdout2)
1. **R1 – điều kiện không thua về Perf:** một thay đổi chỉ được tính phần tăng Cost/Time nếu ΔPerf(holdout2, cặp) ≥ −2 SE so với mốc. Nếu không đạt thì xếp sau, bất kể Tổng.
   - Lý do: Cost/Time là [ƯT], còn Perf là [ĐO]; và sản phẩm ưu tiên độ đúng.
   - Áp R1 vào số hiện có: d3b đạt (−0,9 SE), d3c ở sát biên (−1,97 SE).
2. **R2 – báo Tổng kèm SE**, kết luận theo hiệu cặp (Miller, arXiv 2411.00640). |Δ| ≤ 2 SE thì là hòa. Mốc "≥8" phải đạt bằng **cận dưới** Tổng − 2 SE, hoặc ít nhất ghi rõ khoảng.
3. **R3 – thay R@10 bằng "đủ ngữ cảnh":** tỉ lệ đoạn `source_excerpt` gold có trong các khối đưa vào LLM, chính là phép đo của `d3_budget.py` bên A. R@10 hiện không phân biệt M1 với M2 (K4 vòng 1).
4. **R4 – Time gắn nhãn [ƯT, phụ thuộc model]** cho phần đến từ độ dài output. Chỉ tính phần token *vào* là chắc chắn. Nếu tính cả phần output thì phải ghi đó là output của luna.

## 2. (b) Giao thức B2 = `experiments\H2\protocol.py` (dùng chung cho vòng 3)

```
..\C\.venv\Scripts\python.exe protocol.py --set holdout2 ^
  --base runs\X_s0_M2_holdout2.jsonl,runs\X_s1_...,runs\X_s2_... ^
  --cand runs\Y_s0_...,runs\Y_s1_...,runs\Y_s2_... ^
  --cfg-base "<cfg JSON của X>" --cfg-cand "<cfg JSON của Y>"
```

- **Mẫu:** mỗi cấu hình chạy ≥3 mẫu, với `NONCE` = 0/1/2, tức prompt + "\n"×n để luna sinh mẫu mới. Bên A đã đưa `NONCE` vào H. Mỗi file chạy cần có `.judge_sol.json` (judge = sol).
- **Perf:** tách theo từng câu sao cho tổng đúng bằng Perf của rubric. Self-check trong `test_h.py` khớp `rubric.py` sai lệch < 0,01. Lấy trung bình qua các mẫu rồi so cặp, ra ΔPerf ± SE và ΔTotal ± SE.
- **`t_det`:** đo lại ngay trong tiến trình (`--cfg-*`), một luồng, lấy min của 3 lần. Nếu không truyền cfg thì dùng min qua các mẫu.
- **Đường dẫn:** file chạy có thể nằm ở `H` hoặc `H2`.
- **Hỗ trợ holdout2:** `h_core.SETS` đã có `holdout2` (file chưa mở). `judge.py` lấy tên tập từ đuôi tên file; bản cũ nhận nhầm `_holdout2` thành `holdout`.
- **Hạn chế:** chế độ re-time chỉ chạy với code `H2/h_core`. Cấu hình của A (`UNIT_CAP`, `PROMPT`…) chưa có trong H2. Vòng 3 cần cổng các nút I1/I2/I3 sang H2, hoặc chạy protocol không có `--cfg`.

## 3. (b) B3: cổng s1 theo đồng thuận BM25/dense (`S1_AGREE`), dev, 3 mẫu × 2 cấu hình [ĐO]

Mốc = M2 r3 + verify v3 (B1).

| Cấu hình | Perf | Cost | Time | **Tổng** |
|---|---|---|---|---|
| v3 (3 mẫu) | 9,38 ± 0,02 | 7,90 | 7,90 | 8,64 |
| v3 + B3 (3 mẫu) | 9,45 ± 0,02 | 7,87 | 7,92 | 8,67 |
| **Δ cặp** | **+0,07 ± 0,07** | | | **+0,03 ± 0,035 → hòa** |

- Chỉ 1 câu đổi: nodoc_016 (s1 0,385). Cả 3 mẫu trả lời với trích dẫn đúng 423/QĐ-BVHTTDL Điều 5 Khoản 8, J = 1. Không câu unanswerable nào bị ảnh hưởng.
- **Phát hiện bất lợi cho chính đề xuất của tôi:** BM25 và dense đồng thuận top-1 ở **95/99** câu dev, kể cả 3/4 câu unanswerable. Tín hiệu đồng thuận gần như không mang thông tin, nên B3 thực chất là "bỏ sàn s1".
- Dev không có câu unanswerable nào có s1 < 0,40, nên không đo được rủi ro. **Không khuyến nghị B3** cho cấu hình cuối. Nếu giữ thì chỉ làm cờ để chạy thử trên holdout2.

## 4. (c) Cải tiến tăng Perf thật: C1 "checklist vế câu hỏi" (đã cài, đo dev 3 mẫu)

**Chẩn đoán dev:**
- Các câu J < 2 (sol) mà không bị từ chối đều **trả lời thiếu một vế**: nodoc_005 thiếu mức kéo dài, cx_pp_02 thiếu chủ tọa, cx_md_04 thiếu Bộ trưởng làm Chủ tịch HĐ, nodoc_035 thiếu danh sách thân nhân.
- Trong khi đó ngữ cảnh đủ ở 94/95 câu (số đo của bên A). Nút thắt là **độ đủ của câu trả lời**, không phải retrieval.
- I2 (answer ≤ 60 từ) đi ngược hướng này.

**Cách làm** (`CHECKLIST`, `subquestions()` trong `h_core.py`):
- Tách câu hỏi thành các vế một cách tất định, không gọi LLM: cắt theo `? ; , : và`, chỉ giữ vế có từ hỏi (bao lâu, bao nhiêu, mấy, ai, khi nào, nào, gì, ở đâu, ra sao, … không/chưa ở cuối vế).
- Nếu có ≥2 vế (49/99 câu dev), thêm vào prompt: "Câu hỏi có N vế, trả lời đủ từng vế (1)(2)…; vế nào không có trong ngữ cảnh thì nói rõ; mỗi vế ≥1 claim".
- Câu chỉ có 1 vế giữ nguyên prompt r3.
- 0 lời gọi thêm. Token ra +3%.
- Nguồn: độ phủ sub-question tương quan với đánh giá chất lượng của người (Xie et al., NAACL 2025, arXiv 2410.15531).

**Kết quả dev, 3 mẫu mỗi bên:**

| | Perf | Cost | Time | Tổng |
|---|---|---|---|---|
| v3 | 9,38 ± 0,02 | 7,90 | 7,92 | 8,65 |
| v3 + C1 | 9,43 ± 0,06 | 7,88 | 7,87 | 8,65 |
| **Δ cặp** | **+0,046 ± 0,035** (hòa, 1,3 SE) | | | +0,005 |

Trên 48 câu có ≥2 vế: J 0,927 → **0,951**, A 0,940 → 0,948, B 0,880 → 0,888.

- Hướng đúng như dự đoán, nhưng **chưa có ý nghĩa thống kê**, vì J dev đã ở mức trần 0,93.
- Holdout có tỉ lệ câu nhiều vế và multi_doc cao hơn, nên C1 đáng được đưa vào phép đo holdout2 ở vòng 3. Đây là đề xuất Perf của tôi. Nó **ngược chiều với I2**: nên chọn một trong hai, hoặc nới I2 thành "≤ 60 từ **mỗi vế**".

## 5. Đề nghị cho vòng 3 (holdout2, giao thức §2)
- **Ứng viên:**
  - (i) r3 + v3 (mốc mới);
  - (ii) I1 + v3;
  - (iii) I1 + v3 + C1;
  - (iv) d3b của A (I1 + I2 + I3) + v3.
- Mỗi ứng viên chạy 3 mẫu. Áp R1: cấu hình có ΔPerf < −2 SE thì bị loại dù Tổng cao hơn.
- v3 (vòng 1) không thêm token, và là điều kiện để quote ngắn (I2) không bị gán nhầm nhãn, nên nên có trong mọi cấu hình.
- Ước lượng chi phí luna: 4 cấu hình × 3 mẫu × khoảng 34 câu ≈ 400 lời gọi + judge.

## 6. File mới/đổi trong `C:\LegalRAG\experiments\H2\`

| File | Nội dung |
|---|---|
| `protocol.py` | Giao thức B2 dùng chung: Perf tách theo câu, so cặp, nhiều mẫu, re-time `t_det` |
| `rescore_a.py` | Chấm lại output cache của A (H, chỉ đọc) bằng verify v3 |
| `h_core.py` | Thêm `S1_AGREE` (B3), `CHECKLIST`/`subquestions` (C1), set `holdout2` |
| `judge.py` | Lấy tên tập từ tên file |
| `test_h.py` | Self-check cho splitter và protocol |
| `runs/` | `e06v3s{0,1,2}`, `e06b3s{0,1,2}`, `e06c1s{0,1,2}` (dev) + `.judge_sol.json` |

## Nguồn
- Miller, "Adding Error Bars to Evals", arXiv 2411.00640 — https://arxiv.org/abs/2411.00640
- Xie et al., "Do RAG Systems Cover What Matters? … Sub-Question Coverage", NAACL 2025, arXiv 2410.15531 — https://arxiv.org/abs/2410.15531
- Sufficient Context, arXiv 2411.06037 — https://arxiv.org/abs/2411.06037 (lý do tách tín hiệu đủ ngữ cảnh khỏi cờ `insufficient`)
- Bên A vòng 1: `docs/research/debate3/A_round1.md`; bên B vòng 1: `B_round1.md`
