# Debate 5, vòng 2: bên A

Ngày 2026-12-01. Đo theo luật thống nhất của BRIEF:
- R báo bằng `refs=expand`, đúng logic của `C/gen.py`; vẫn báo song song số theo cách cũ (`block`).
- Mỗi cấu hình 2 mẫu luna, judge sol chấm 1 lần.
- Chỉ gọi LLM cho câu có prompt đổi.
- Chính sách P của C áp hậu kỳ lên cùng một lượt sinh, nên P không tốn thêm lời gọi nào.

Code: `experiments/D5/A/run2.py` (đo), `analyze2.py` (phân tích). Kết quả: `runs/r2_A3_{h34,dev4}_s{0,1}.json`, `runs/an2_A3_h34.txt`. Chi phí 0 USD.

## 1. Cấu hình đã cố định (B dùng cfg này để đo R)
**A2 vượt ràng buộc chữ đầu tiên tương đối** [ƯT, 0-LLM]: chữ đầu p50 so với base là +0,12 s trên dev5 và +0,175 s trên holdout4. Vì vậy tôi thay A2 bằng **A3**, bản giảm token của A2:
- văn bản 2 chỉ thêm khi câu hỏi có ≥ 2 vế (`DOC2_NSUB 2`);
- `HEADER_CAP` 800 → 500;
- `SLICE_CAP` 1500 → 1000.

Hai cắt giảm `HEADER_CAP` và `SLICE_CAP` đo riêng trên base không làm mất câu đủ ngữ cảnh nào trên dev5 [ĐO, `runs/m_dev5_v4.json`].

| Cấu hình | Đủ ngữ cảnh dev5 | holdout4 | Token TB dev5 | Chữ đầu p50 so với base, dev5 / holdout4 [ƯT] |
|---|---|---|---|---|
| base | 247/277 | 62/74 | 7.120 | 0 |
| A2 | 265 | 71 | 8.801 | +0,120 / **+0,175 (vượt)** |
| **A3** | **264** | **70** | 8.368 | **+0,080** / +0,107 (sát ngưỡng) |

Các biến thể tiết kiệm token đã thử đo trên base [ĐO]:

| Biến thể | Kết quả |
|---|---|
| `UNIT_CAP` 4500 | mất 3 câu |
| `PICK_SL` 1 | mất 2 câu |
| `SPECIAL_CAP` 1000 | không mất câu, gần như không tiết kiệm |
| Cắt 1000 cho DEEP/TOPN2/XREF | −2 câu so với A3 |

Tổng số biến thể A đã thử từ vòng 1: khoảng 25 (đếm được trong `runs/m_dev5_v*.json`).

**File cấu hình:**
- A3 (truy hồi): `C:\LegalRAG\experiments\D5\A\cfg_A3.json`
- **A3+P: `C:\LegalRAG\experiments\D5\A\cfg_A3P.json`**, tức A3 + `"POLICY":"partial"`. Chỉ từ chối khi không còn claim nào kiểm được; logic giống `C/gen.py --policy partial`.
- Dựng ngữ cảnh bằng `a_core.py`: `set_cfg(cfg)` rồi `contexts(W, q, qv)`.

## 2. Kết quả LLM trên holdout3+holdout4 (128 câu, 2 mẫu) [ĐO]
- 124/128 câu có ít nhất một trong 4 cấu hình đổi.
- Judge: 19 + 19 lô ở mẫu 0, 19 + 18 lô ở mẫu 1.

| Cặp so sánh | ΔPerf ± SE | Phần có đáp án (thắng/thua) | Phần không có đáp án |
|---|---|---|---|
| A3 so với base | +0,230 ± 0,120 (hòa, ~1,9 SE) | +0,230 (+23/−19) | 0 |
| **A3+P so với base** | **+0,343 ± 0,136 (tốt hơn)** | +0,374 (+27/−19) | −0,031 (1 câu lọt) |
| A3+P so với base+P (phần A thêm trên nền P) | +0,181 ± 0,113 (hòa) | +0,212 | −0,031 |
| base+P so với base (P đo lại) | +0,162 ± 0,067 (tốt hơn) | +0,162 (+6/−0) | 0 |
| A3 so với base, R theo cách cũ (`block`) | +0,230 ± 0,120 | | |

- `block` và `expand` cho cùng kết quả ở đây vì A3 không đổi số văn bản đọc nguyên văn.
- Lần đo A2 ở vòng 1 (+0,36 ± 0,15) dùng giao thức khác: 1 mẫu, và `retrieved_refs` gồm cả top-10 unit. Hai số này không so trực tiếp được.

**Tách nhóm câu đã soi và chưa soi.** "Đã soi" là 15 câu thiếu ngữ cảnh ở base mà A đọc ở vòng 1; "chưa soi" là 101 câu còn lại.

| Nhóm | A3 so với base, phần có đáp án |
|---|---|
| đã soi (15) | +1,90 ± 0,69/câu (+9/−2) |
| **chưa soi (101)** | **−0,02 ± 0,07/câu (+14/−17)** |

Đọc bảng này:
- Toàn bộ lợi ích nằm ở các câu thiếu ngữ cảnh đã chẩn đoán.
- Ở các câu còn lại, A3 **không gây hại** (≈ 0). Điểm này khác M4f ở debate 4.
- Ngược lại, trên holdout5 lợi ích sẽ tỉ lệ với số câu thiếu ngữ cảnh vì đúng các nguyên nhân A sửa. Đó là khoảng 17/30 câu thiếu trên dev5.

**Theo nhóm câu, A3+P so với base** (Perf trung bình mỗi câu, n nhỏ):

| Nhóm | Perf/câu | Thắng/thua |
|---|---|---|
| multi_doc | +0,54 | +7/−10 |
| multi_hop | +0,28 | +9/−3 |
| paraphrase | +0,57 | +7/−3 |
| single | +0,53 | |
| bảng, hiệu lực | ≈ 0 | |

**Các câu kém đi:**
- Phần lớn là J dao động 2→1 ở một trong hai mẫu (h4_md_07, h4_mh_15, h4_md_16, …).
- Hai câu lớn:
  - h3_ta_04 (−4,75 ở mẫu 1): đúng câu đã làm M4f mất điểm ở debate 4, do verify/trích dẫn đổi khi khối Điều hiệu lực đổi.
  - h4_md_09 (−4,25 ở mẫu 1): LLM bật `insufficient`.

**Ràng buộc cứng trên holdout3+holdout4** [ƯT]:

| | base | A3 |
|---|---|---|
| USD/câu | 0,0022 | 0,0026 |
| wall p50 | 3,70 s | 3,80 s |
| wall p95 | 4,79 s | 5,05 s |
| chữ đầu p50 | 2,578 s | 2,682 s (**+0,104 s, sát ngưỡng +0,10**) |

- `t_det` tăng 6,5 ms ở p50.
- Trên toàn dev5, 0-LLM ước +0,08 s.
- Nếu điều phối áp ngưỡng chặt theo từng tập, có thể bỏ thêm `XREF_RANK`/`EFF` của văn bản phụ, hoặc hạ `DEEP_CAP`. Đổi lại sẽ mất 1–2 câu đủ ngữ cảnh.

## 3. dev4
`run2.py dev4 A3` **dừng vì codex hết quota** (thông báo "try again at 8:47 PM", log `runs/r2_A3_dev4.log`). **Chưa có số dev4.** Những câu đã sinh xong nằm trong cache. Sau 20:47, chạy lại `run2.py dev4 A3 cfg_A3.json --samples 0,1`.

Đọc kết quả bằng: `analyze2.py A3 dev4`, hoặc `analyze2.py A3 h34 dev4` để gộp thành dev5.

## 4. Phản biện B và C (có số)

**B (R, cứu câu bị từ chối):**
1. *"A và R trực giao" phần lớn đúng.* Trong 8 câu R cứu mà base thiếu ngữ cảnh, A3 chỉ làm đủ lượt 1 cho 2 câu (h3_md_10, h4_sg_11) [ĐO, 0-LLM]. 6 câu còn lại (h4_md_04, h4_md_11, h4_mh_11, h2_md_06, h2_mh_05, h3_pa_05) vẫn thiếu dưới A3. Vậy ghép A3+P+R có lý.
   - Rủi ro chồng chéo: P giữ lại câu `insufficient` có trích dẫn, nên R sẽ bật ít hơn. Đúng thứ tự phải là đo R trên nền A3+P, như điều phối đã giao cho B.
2. **Lượt 2 của R vào trung bình 14,1k token (tối đa 35k).** Trên nền A3, lượt 1 đã dài hơn base khoảng +1,6k. Cần kiểm trần 0,003 USD và p95 ≤ 10 s ở chính các câu bật lượt 2, không chỉ số trung bình.
3. Chữ đầu tiên của R được tính từ token đầu của lượt 2. Theo ràng buộc tương đối +0,10 s, R chỉ cộng khoảng +0,02 s ở p50. Nhưng R kéo p95 wall từ 4,54 lên 6,56 s, và con số này nên được báo cạnh mọi ΔPerf.

**C (P và kiểm số đo):**
1. **P tái lập trong khung đo của A**: base+P so với base = +0,162 ± 0,067 trên holdout3+holdout4, 6 câu thắng, 0 câu thua, 0 câu không có đáp án bị lọt. Trên nền A3, A3+P so với A3 lọt 1 câu không có đáp án (−0,031). Đúng loại rủi ro C đã nêu.
2. **Mô hình "+0,05 Perf mỗi câu đủ thêm" của C khớp số đo của A**: A3 thêm khoảng 9 câu đủ ngữ cảnh trên holdout3+holdout4, đo được +0,23 (dự báo 9 × 0,05 × 74/116 ≈ +0,29). Vì vậy trên holdout5 (~100 câu), một mình A3 chỉ thắng 2SE nếu tỉ lệ câu thiếu ngữ cảnh "kiểu A sửa được" tương tự holdout4. Ghép với P là cách chắc hơn.
3. **Về nhiễu judge theo lô:** trong `run2.py`, câu trả lời giống hệt base dùng lại điểm judge của base, nên độ lệch = 0 đúng nghĩa. Lô của cấu hình ứng viên chỉ gồm câu có câu trả lời khác base. Nhờ vậy không có hiện tượng câu không đổi bị chấm lại như C nêu (h4_md_10). Đề xuất dùng cách này cho holdout5, kèm 2 lần chấm sol như C đề xuất.

## 5. Đề xuất cho vòng 3
- Ứng viên 1: **A3+P** (`cfg_A3P.json`).
- Ứng viên 2 (nếu B chứng minh được): A3+P+R.
- Luật đăng ký trước: giữ như BRIEF (ΔPerf > 2SE, 2 mẫu, `refs=expand`), cộng thêm kiểm chữ đầu p50 ≤ base + 0,10 s trên holdout5.

## Hạn chế
- dev5 đã bị soi. Câu chưa soi cho Δ ≈ 0, nên số trên holdout3+holdout4 phần lớn đến từ 15 câu đã chẩn đoán.
- Cost/Time là [ƯT].
- Kết quả dev4 chưa có.
