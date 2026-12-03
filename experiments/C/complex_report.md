# Bộ câu khó (legal_benchmark_complex, 31 câu): kiến trúc hội tụ, nhánh mặc định của C, chạy nguyên trạng

Ngày chạy: 2026-11-26. Script: `exp11_complex.py` (chạy), `exp11b_analyze.py` (phân tích sau khi đã chấm). Output: `complex_pred_C.jsonl`, `complex_log.json`.

**Pipeline**, không chỉnh theo bộ này:
1. Regex số hiệu.
2. Dense qwen3-embedding-8b, lấy top-5 Điều.
3. Thêm tối đa 3 Điều dẫn chiếu trong cùng văn bản.
4. Thêm chú thích VBHN `[n]`.
5. Thêm header của tối đa 2 văn bản trong top-5.
6. Đưa ngữ cảnh cho `nvidia/nemotron-3-ultra-550b-a55b:free`.

Thay đổi duy nhất so với vòng 2: prompt cho phép trả "Không có trong dữ liệu" kèm `citations: []`.

Trước khi chấm, script chỉ đọc trường `question`. Gold chỉ được đọc sau khi chấm, và chỉ để phân tích lỗi.

## Tiến độ, request, chi phí

- **4 request LLM thành công** (gộp 7 + 6 + 6 + 6 câu), tức **25/31 câu đã trả lời**.
- Request thứ 5 bị **429: hết quota free trong ngày** (`free_model_daily_requests` 52/50, dùng chung với D). Tôi dừng và lưu tiến độ.
- **Chưa chạy 6 câu:** cx_vr_04, cx_vr_05, cx_un_01–04. Nghĩa là **cả 4 câu unanswerable chưa đo**.
  - Chạy tiếp ngày mai bằng `exp11_complex.py`: script tự bỏ qua các batch đã xong, chỉ cần thêm 1 request cho 6 câu còn lại.
- Token: 111k vào, 23,5k ra; ngữ cảnh khoảng 11k ký tự/câu (median).
- Chi phí trả phí (query embedding): **0,00003 USD**.
- Latency: không đo (gộp lô, model free).

## Điểm (score.py; câu thiếu bị tính 0)

| Category | n | cite văn bản | cite văn bản+Điều any / cov | cite +Khoản any / cov | recall@5 Điều | recall@10 Điều |
|---|---|---|---|---|---|---|
| multi_doc | 6 | 1,00 | 1,00 / 0,57 | 0,83 / 0,32 | 0,65 | 0,65 |
| multi_hop | 6 | 1,00 | **1,00 / 1,00** | 1,00 / 0,89 | 1,00 | 1,00 |
| paraphrase | 5 | 1,00 | **1,00 / 1,00** | 1,00 / 1,00 | 1,00 | 1,00 |
| table_appendix | 5 | 1,00 | 0,20 / 0,10 | 0,20 / 0,10 | 0,80 | 0,80 |
| validity_reasoning | 5 (3 đã chạy) | 0,60 | 0,60 / 0,43 | 0,60 / 0,43 | 0,43 | 0,43 |
| **ALL** (không tính unanswerable) | 27 | 0,93 | 0,78 / 0,63 | 0,74 / 0,55 | 0,78 | 0,78 |
| unanswerable | 4 | `abstain_no_cite` = 0,00 (**chưa chạy**, câu thiếu bị tính 0) | | | | |

Chỉ tính 25 câu đã trả lời: cite văn bản+Điều any 0,84 / cov 0,68; recall@10 Điều 0,84.

## Từng câu sai và nguyên nhân (phân tích sau khi chấm)

| Câu | Kết quả | Nguyên nhân |
|---|---|---|
| cx_ta_01, ta_02, ta_03, ta_04 | Nội dung trả lời **đúng** (giá 3.996.300đ, chưa gồm mạch máu nhân tạo; 45/30 ngày làm việc; trong ngày / ≤ 3 ngày, 128.000đ; BTC + NHNN, hằng năm). Điểm cite Điều = 0 | **Lệch quy ước nhãn.** Gold gán đáp án trong phụ lục cho "Điều 1" (Điều ban hành phụ lục), còn LLM trích "Phụ lục I, STT 4". Retrieval vẫn lấy được bảng (3/3 excerpt có trong ngữ cảnh ở ta_03 và ta_04). Một quy tắc tất định "phụ lục → Điều ban hành phụ lục" sẽ sửa được, nhưng chưa áp dụng vì luật chạy không cho chỉnh theo bộ này. |
| cx_ta_05 | Đúng (0%, đến hết 30/4/2026); cov 0,5 | Cùng lỗi quy ước nhãn phụ lục, ở ref Điều 1. |
| cx_md_05 | **Sai nội dung**: trả lời thủ tục "không phải đánh giá rủi ro" | **Retrieval hụt.** Chỉ 1/4 excerpt có trong ngữ cảnh. Thiếu TT 17/2026 Điều 3 Khoản 3 và Điều 4: đây là văn bản sửa "30 ngày" thành "28 ngày" bằng câu chữ sửa đổi, vốn ít trùng nghĩa với câu hỏi. Văn bản sửa đổi của văn bản không có trong kho là điểm yếu thật của retrieval cấp Điều. |
| cx_md_04 | Trả lời **sai một phần**: "không nêu rõ năm" (gold: 2035) | **Retrieval hụt một phần** (2/3 excerpt). Mục "Đến năm 2035… Ninh Thuận 1" nằm sâu trong Chiến lược kèm QĐ 438 (Điều 1, văn bản dài), không lọt top-5. LLM đã đúng khi không bịa năm. |
| cx_md_01, md_02, md_06 | Nội dung đúng (ngày bỏ của Bộ/tỉnh, 4 TTHC; 4+1 QĐ bị bãi bỏ; Lai Châu bỏ 4 TTHC); cov 0,25–0,75 | **Trích thiếu ref phụ.** Gold đòi cả Điều 2 (hiệu lực) của từng văn bản; LLM chỉ trích Điều chính hoặc "Phụ lục". Ở md_01 và md_06 retrieval cũng chỉ có một phần ref (recall 0,5–0,75). |
| cx_vr_02 | Đúng (giữ mẫu cũ theo chuyển tiếp, hiệu lực 17/3/2026); cov 0,67 | Thiếu ref Điều 1 Khoản 3 (khoản thay mẫu). Retrieval không lấy Điều 1. |
| cx_vr_03 | Đúng (QĐ 39/2017 bị bãi bỏ bởi 18/2026); cov 0,5 | Thiếu ref Điều 2 Khoản 1 (ngày hiệu lực). Retrieval không lấy Điều 2. |
| cx_vr_04, vr_05, cx_un_01–04 | Chưa chạy | Hết quota (429). |

## Nhận xét

- **Mạnh:** multi_hop 6/6 và paraphrase 5/5 trích đúng văn bản+Điều trọn vẹn. Mở rộng dẫn chiếu nội văn bản và dense đã xử lý được diễn đạt đời thường.
- **Yếu thật** (retrieval cấp Điều không đủ):
  - (i) multi_doc cần ≥ 2 văn bản kèm Điều hiệu lực của từng văn bản: top-5 chia cho 2 văn bản thì thiếu chỗ.
  - (ii) Văn bản sửa đổi câu chữ (md_05).
  - (iii) Mục sâu trong văn bản dài kèm theo QĐ (md_04).
  - Đây đúng là các trường hợp nhánh "đọc nguyên văn bản" của D (§5 C_round3) nhắm tới: câu hỏi mức văn bản, độ tin cậy retrieval thấp, nhiều văn bản ngắn. Bộ này ủng hộ việc giữ nhánh fallback đó.
- **Không phải lỗi retrieval:** 4,5/5 câu table_appendix mất điểm do quy ước nhãn phụ lục. Nội dung trả lời đúng.
- **Rủi ro:** n nhỏ (25 câu đã chạy). Câu trả lời chỉ được tôi đối chiếu bằng mắt với ground_truth, chưa có judge. Unanswerable chưa đo.
