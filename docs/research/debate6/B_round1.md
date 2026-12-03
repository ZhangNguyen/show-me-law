# Debate 6, vòng 1, bên B: Jev cho truy hồi (chọn văn bản, chọn Điều)

Ngày 2026-12-02. Vai: hướng 2 trong BRIEF (Jev chọn văn bản thứ hai cho multi_doc, chọn Điều, rerank).
Mọi số trên **dev6** (dev5 + holdout5 = 401 câu: 369 có đáp án, 32 không). Toàn bộ dev6 **đã bị soi**, không có câu "chưa soi".
[ĐO] là đo thật, [ƯT] là ước tính theo mô hình rubric 06. **Chi Jev: 0,00706 USD / 115 lời gọi** (trần B 0,015). **0 lời gọi codex mới.**

## Kết luận ngắn
- **Không có ứng viên Jev-truy-hồi nào đáng chạy LLM hay chấm holdout6.** Lý do không phải Jev xếp hạng kém (Jev xếp Điều tốt hơn dense rõ rệt), mà là:
  1. **Trần lợi ích nhỏ.** Nếu sửa *hoàn hảo* mọi lỗi truy hồi lượt 1 của K1 thì Perf tăng tối đa: văn bản thiếu +0,08 (dev6) / +0,10 (holdout5), Điều thiếu +0,27 / +0,42. Thực tế Jev chỉ vá được khoảng 1/5 phần Điều, nên kỳ vọng ≤ +0,05–0,09, dưới 2SE (holdout5: SE 0,19).
  2. **Độ trễ.** Muốn Jev đổi ngữ cảnh lượt 1 thì phải gọi Jev *trước* LLM: +0,87 s chữ đầu p50 [ĐO độ trễ Jev], trong khi trần là +0,10 s. Loại ngay.
  3. **Chi phí.** Biến thể song song (Jev chạy cùng lượt 1, thấy Điều thiếu thì kích lượt 2 sớm) đẩy holdout5 từ 0,00288 lên khoảng 0,00304 USD/câu [ƯT], vượt trần 0,003.
- **Đóng góp cho vòng 2:** tín hiệu "Điều Jev chọn chưa có đủ trong ngữ cảnh lượt 1" là một đặc trưng rẻ (state chỉ gồm tiêu đề Điều, khoảng 2k token) cho gate của A. Riêng nó thì yếu: ở τ = 0,5 bắt 5/19 câu thiếu ngữ cảnh, báo nhầm 2/30.

## 1. Tái tạo K1 [ĐO]
- Copy `experiments/D5/final` sang `experiments/D6/B/k1/`, gồm code, cache LLM, cache embedding và runs gốc trong `runs_d5ref/`. Sửa ba chỗ: (a) holdout5 là tập dev, có thêm tập `dev6`; (b) thư mục làm việc codex riêng; (c) retry khi `os.replace` cache embedding bị Windows khóa tạm.
- `run_final.py {dev5,holdout5} {base,K1} --cache-only`: **8/8 file trùng từng bản ghi** với D5 (bỏ trường thời gian `t_det_ms`), 0 lời gọi codex mới.
- `score_final.py` với file judge sol gốc:
  - dev5: Perf 8,885 → 9,170, **ΔPerf +0,285 ± 0,085**.
  - holdout5: 8,152 → 8,732, **ΔPerf +0,581 ± 0,186**, 0 câu kém đi.
  - Ràng buộc [ƯT] holdout5: 0,00288 USD, p50 3,86 s, p95 7,25 s, chữ đầu p50 2,58 s.
  - Đúng các số trong báo cáo 11.

## 2. Chẩn đoán truy hồi 0-LLM trên dev6 (`experiments/D6/B/diag.py` → `diag_dev6.json`)
Đủ ngữ cảnh = mọi đoạn `source_excerpt` có trong ngữ cảnh (cách đo của d4_suff). Lượt 1 = ngữ cảnh K1; lượt 2 = K20 + mở rộng theo vế (ngữ cảnh R).

| Nhóm | n | đủ NC lượt 1 | đủ NC lượt 2 | đủ văn bản vàng trong sel | văn bản vàng trong fused top-k (1/2/3/5/10) |
|---|---|---|---|---|---|
| Tất cả | 369 | 326 | 350 | 360 | 297/357/364/367/369 |
| multi_doc | 64 | 46 | 56 | 56 | 0/54/60/62/64 |
| multi_hop | 64 | 51 | 59 | 64 | 63/64/64/64/64 |
| paraphrase | 64 | 59 | 62 | 63 | — |
| còn lại | 177 | 170 | 173 | 177 | — |

Phần Perf K1 bị mất (tối đa 9,25/câu có đáp án; trung bình 2 mẫu; nhãn = judge sol sẵn có) [ĐO]:

| Nhóm câu | n | Perf mất / câu có đáp án (dev6) | holdout5 riêng |
|---|---|---|---|
| ngữ cảnh lượt 1 đủ (lỗi do sinh/trích dẫn) | 326 | 0,56 | 0,75 |
| đủ văn bản nhưng thiếu Điều/đoạn | 34 | **0,27** | **0,42** |
| thiếu văn bản vàng trong sel | 9 | **0,08** | **0,10** |

- **Hướng "Jev chọn văn bản thứ hai" có trần rất thấp.** Chỉ 9/369 câu thiếu văn bản (8 multi_doc + 1 paraphrase). 3/9 câu đã được R cứu (J = 2), và mọi văn bản vàng đều nằm trong fused top-10.
- Phần mất lớn nhất (0,56) nằm ở câu đã đủ ngữ cảnh, tức thuộc khâu sinh và trích dẫn (hướng của C), không phải truy hồi.

## 3. Jev E1: chọn văn bản cho multi_doc (`jev_exp.py e1`, `an_e1.py`) [ĐO]
- State gồm câu hỏi, 6 thẻ văn bản fused top-6 (số hiệu + tiêu đề ≤ 160 ký tự) và một dòng hướng dẫn. Hỏi 6 `noul` "[D#] cần để trả lời".
- 64 câu multi_doc: 977 token, 4,1e-5 USD/lời gọi, độ trễ p50 0,87 s, p95 1,00 s.
- **AUC phân biệt văn bản vàng: Jev 0,989, thứ hạng fused 0,982.** Bỏ hạng 0: 0,987 so với 0,972. Jev hơn không đáng kể; truy hồi tất định vốn đã gần trần.
- Chính sách "thêm ứng viên ngoài sel có p > τ" (tối đa 2), chia bộ:

| τ | cal (dev4+h3, 28 câu): đủ văn bản / số văn bản thêm | test (h4+h5, 36 câu) |
|---|---|---|
| K1 | 27 / 0 | 29 / 0 |
| 0,5 | 27 / 3 (thêm nhầm) | 35 / 8 |
| 0,7 | 27 / 0 | 33 / 4 |
| 0,8 | 27 / 0 | 31 / 2 |

- Bộ cal gần như không có câu lỗi (1 câu, văn bản vàng ở hạng 7, ngoài top-6), nên **không hiệu chỉnh được τ**.
- Ở test, τ = 0,7 vá được 4 câu. Trong đó h5_md_05 và h5_md_12 đã được R cứu sẵn; lợi thật chỉ còn khoảng 2 câu (h4_md_11, h5_md_08), tức ΔPerf ≲ +0,02 [ƯT].
- Chưa đo tỉ lệ thêm nhầm ở câu không phải multi_doc: lúc chạy không biết loại câu, nên phải gọi Jev cho mọi câu.

## 4. Jev E2: chọn Điều trong văn bản top-1 (`jev_exp.py e2`, `an_e2.py`, `e2_policy.py`) [ĐO]
- State là câu hỏi và tiêu đề văn bản. Hỏi một `choice`; criteria là **tiêu đề của mọi Điều** trong văn bản (≤ 110 ký tự, trung bình 47 Điều).
- Áp dụng khi văn bản top-1 có ≥ 8 Điều và câu có Điều vàng trong văn bản đó: 167/401 câu.
- Mẫu 49 câu: cả 19 câu lượt 1 thiếu ngữ cảnh, cộng 30 câu đủ ngữ cảnh chọn ngẫu nhiên (seed 6). 2.012 token, 8,6e-5 USD/lời gọi, độ trễ p50 0,88 s, p95 0,97 s.

Recall Điều vàng (k = 1/2/3/5/10):

| Tập | Jev | dense (thứ hạng Điều trong văn bản) | dense top5 ∪ Jev top2 |
|---|---|---|---|
| Mẫu 49 câu (69 Điều vàng) | 39/50/59/64/68 | 36/43/49/54/62 | 64 |
| 19 câu lượt 1 thiếu NC (31 Điều) | **16/21/25/28/30** | 11/13/14/17/24 | 26 |
| 30 câu lượt 1 đủ NC (38 Điều) | 23/29/34/36/38 | 25/30/35/37/38 | 38 |
| cal dev4+h3 (24 câu) | 20/26/29/30/34 | 17/21/24/27/33 | 33 |
| test h4+h5 (25 câu) | 19/24/30/34/34 | 19/22/25/27/29 | 31 |

- **Jev là bộ xếp hạng Điều tốt hơn dense ở các câu khó**, ví dụ valid_020 (hạng 9 → 1), h4_pa_04 (6 → 1), h4_md_08 (44 → 1), h4_md_11 (6 → 1). Ở các câu dễ thì ngang dense.
- Nhưng `choice` chỉ dồn xác suất cho **một** nhãn. Với câu multi_hop thì Điều thứ hai thường chỉ có p ≤ 0,05, nên Jev top-2 bỏ sót các Điều vế 2: h2_mh_04 Đ45, h5_mh_03 Đ35, h2_mh_01 Đ4.
- Đủ ngữ cảnh khi gắn Jev top-2 Điều (toàn văn Điều, cap 6000) vào ngữ cảnh lượt 1: **19 câu thiếu → 4 câu đủ** (cal 2, test 2); 30 câu đủ vẫn đủ. Thêm trung bình 1.190 ký tự (p90 3.489).
- Gắn vào ngữ cảnh lượt 2: **0 câu đổi** (41/49 trước và sau), vì K20 đã chứa các Điều đó.
- Kỳ vọng nếu LLM khai thác đủ 4 câu vá được: ΔPerf ≈ +0,03 trên dev6 [ƯT], kèm +0,87 s chữ đầu.

### Biến thể kích hoạt song song (không đổi lượt 1)
- Jev chạy cùng lượt 1. Nếu Điều top của Jev (p ≥ τ) chưa có toàn văn trong ngữ cảnh lượt 1 thì kích lượt 2 R ngay.
- Ở τ = 0,5: bắt 5/19 câu thiếu NC, báo nhầm 2/30 câu đủ NC. Cal là 2/1, test là 3/1.
- Ngoại suy ra 401 câu: khoảng 15 lượt 2 thêm (≈ 3,7%) [ƯT].
  - Chi phí: +0,0033 USD × 3,7% (lượt 2) + khoảng 3,6e-5 USD (Jev) ≈ +0,00016 USD/câu. holdout5 thành khoảng 0,00304 USD/câu, **vượt trần 0,003** [ƯT].
  - Lợi lạc quan +0,04 [ƯT] (4 câu có ngữ cảnh lượt 2 đủ).
- **Không đủ điều kiện chạy LLM.**

## 5. Độ trễ và chi phí Jev (ledger `experiments/D6/B/jev_ledger.jsonl`) [ĐO]
- 115 lời gọi, độ trễ p50 0,87 s, p95 1,00 s, tối đa 2,0 s, tổng chi 0,00706 USD.
- B không tự kiểm tính tất định (lần gọi lặp đều trúng cache). Tiếng Việt chỉ khoảng 1,6–1,8 ký tự/token [ĐO], có vẻ cộng thêm một phần token cố định mỗi request [ƯT], nên state 2 KB đã khoảng 1.000 token.
- Gọi trước LLM: chữ đầu +0,87 s (p50), vi phạm trần +0,10 s. Gọi song song: độ trễ Jev (< 1,0 s) nằm gọn trong lượt 1 (chữ đầu khoảng 2,5 s), chỉ còn vướng chi phí.

## 6. Báo theo yêu cầu BRIEF
- **Câu có / không có đáp án:** mọi phép đo truy hồi ở trên là trên 369 câu có đáp án. Jev E1/E2 không chạy trên 32 câu không có đáp án vì không có nhãn Điều. Không có cấu hình nào đổi đầu ra, nên Δ ở câu không có đáp án = 0.
- **Câu đã soi / chưa soi:** 401/401 đã soi (dev6), không có phần chưa soi.
- **Số biến thể đã thử:**
  - E1: 2 prompt (1 smoke dùng instructions dài, 1 bản chính), 4 ngưỡng.
  - E2: 2 (1 smoke hỏng do lỗi regex làm méo tiêu đề, đã bỏ; 1 bản chính).
  - Chính sách: thêm Jev top1/top2 vào lượt 1, vào lượt 2, kích lượt 2 ở 4 ngưỡng.
- **Nguồn:** https://openrouter.ai/docs/guides/features/decisions, https://openrouter.ai/docs/guides/community/jev.

## 7. Đề xuất cho vòng 2
1. B **không đề xuất cấu hình Jev-truy-hồi** để chấm holdout6. "Không dùng Jev cho truy hồi" là kết luận vòng 1 của B.
2. Nếu A có gate Jev chạy song song, có thể ghép **câu hỏi E2 vào cùng request** (thêm một `choice` trên tiêu đề Điều). Đặc trưng "Điều Jev chọn chưa có toàn văn" bổ sung cho tín hiệu "đủ ngữ cảnh". Cần đo AUC gộp trên nhãn của A (B còn 0,0079 USD).
3. Nếu sau này cần kích theo từng vế, dùng một `choice` cho mỗi vế (`subquestions`). Chi phí tăng gần tuyến tính theo số vế (criteria lặp lại), nên chỉ đáng làm khi trần USD được nới.
4. B sẽ viết runner `experiments/D6/final/` (từ bản sao đã tái tạo ở `experiments/D6/B/k1/`) cho K1 và ứng viên vòng 2.

## File
- `experiments/D6/B/k1/` (runner sao chép, đã tái tạo K1), `diag.py`, `diag_dev6.json`, `perfq.py`
- `jev_exp.py`, `jev_e1.jsonl`, `jev_e2.jsonl`, `an_e1.py`, `an_e2.py`, `e2_policy.py`, `e2_policy.json`, `e2_eligible.json`
- `jev_cache.json`, `jev_ledger.jsonl`
