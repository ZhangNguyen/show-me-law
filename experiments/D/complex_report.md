# D trên bộ khó (legal_benchmark_complex, 31 câu): CHƯA XONG, đã chạy 24/31 câu

Ngày 2026-11-26.
- Pipeline vòng 2 giữ nguyên (`nav2.py`): regex số hiệu → router LLM danh mục → đọc **nguyên văn bản**. Wrapper: `complex.py`.
- Model: `nvidia/nemotron-3-ultra-550b-a55b:free`. $0 trả phí.

## Cấu hình và cách chạy
- **Router: tối đa 2 văn bản/câu.** Đây là giới hạn sẵn có trong code (`prompt "tối đa 2"`, `routed()[:2]`). Không sửa.
- **Thay đổi duy nhất trong prompt:** cho phép trả `"Không có trong dữ liệu"` với citations rỗng.
- **Gộp lô:** router chạy cả 31 câu trong 1 request. Phần trả lời gộp theo văn bản, ngân sách **400k ký tự/pack** (vòng 2 là 170k) để vừa quota, ra 3 pack, mỗi pack khoảng 10 văn bản. Như vậy khó hơn triển khai thật, vốn chỉ đọc 1–2 văn bản/câu.
- **Không đọc gold trước khi chạy.** Chỉ đọc trường `question`.
- Sau khi chấm, chỉ đọc gold của 24 câu đã trả lời. Gold của 7 câu còn treo **chưa đọc**, để lần chạy tiếp vẫn sạch.

## Tiến độ: dừng do giới hạn 50 request free/ngày (429 free-models-per-day)
- Xong: 1 request router (31 câu) + 2/3 pack trả lời (24 câu).
- Pack 3 bị 429. Có 4 lần thử lại; quota hiện báo used 52/50, nên có thể các lần thử lại cũng bị tính.
- **Còn treo 7 câu:** cx_md_01, cx_md_04, cx_md_06, cx_ta_03, cx_ta_05, cx_pp_03, cx_vr_01.
- Chạy tiếp ngày mai, tự bỏ qua câu đã xong:
  ```
  python complex.py answer 400000
  python complex.py pred
  python C:\AI\LegalRAG\scripts\eval\score.py --gold C:\AI\LegalRAG\data\eval\legal_benchmark_complex.jsonl --pred C:\AI\LegalRAG\experiments\D\complex_pred_D.jsonl
  ```

## Điểm theo score.py (ĐO THẬT)

**Chấm trên 24 câu đã trả lời** (20 câu có ref + 4 unanswerable; `complex_score_answered.json`):

| Category | n | cite doc | cite doc+Điều (any / cov) | doc+Điều+Khoản cov |
|---|---|---|---|---|
| multi_doc | 3 | 1,00 | 1,00 / 0,58 | 0,58 |
| multi_hop | 6 | 1,00 | 1,00 / 0,78 | 0,67 |
| table_appendix | 3 | 1,00 | **0,00 / 0,00** | 0,00 |
| paraphrase | 4 | 1,00 | 1,00 / 1,00 | 0,75 |
| validity_reasoning | 4 | 1,00 | 1,00 / 0,79 | 0,71 |
| **ALL (có ref)** | **20** | **1,00** | **0,85 / 0,68** | **0,58** |
| unanswerable (abstain_no_cite) | 4 | **4/4 = 1,00** | | |

Chấm trên cả 31 câu, 7 câu treo tính 0 (output score.py, chỉ để tham khảo): ALL n=27 cho cite doc 0,741 và doc+Điều any 0,630.

**Router chọn đúng văn bản: 20/20** câu có ref đã trả lời. Mọi văn bản gold đều nằm trong ≤2 văn bản router chọn, kể cả 3 câu multi_doc cần 2 văn bản. Chưa biết với 7 câu treo.

## Từng câu sai và nguyên nhân (chỉ 24 câu đã trả lời)

| Câu | Mất điểm ở đâu | Nguyên nhân |
|---|---|---|
| cx_ta_01, cx_ta_02, cx_ta_04 | Điều = 0. D trích "Phụ lục I, STT 4" / "Phụ lục, I.A" / "Phụ lục 2, Phần II…". Gold quy ước gán "Điều 1" (Điều ban hành phụ lục) | **Quy ước nhãn**, không phải sai nội dung. Đáp án khớp gold: 3.996.300đ chưa gồm mạch máu nhân tạo; 45 / 30 ngày làm việc; BTC + NHNN, hằng năm. Sửa được tất định bằng luật "Phụ lục → Điều ban hành phụ lục" trong bước chuẩn hóa trích dẫn |
| cx_md_05 | Thiếu TT Điều 1 K1 và Điều 4; 814 trích theo phụ lục | Quy ước phụ lục (như trên) + **LLM trích thiếu**. Nội dung đúng: nơi nộp, các hình thức nộp, 28 ngày |
| cx_md_02 | Thiếu Điều 2 (hiệu lực) của cả 2 QĐ | **LLM bỏ sót**: kể đủ các cơ quan nhưng không nêu ngày hiệu lực. Câu trả lời thiếu một ý |
| cx_mh_01, cx_mh_03 | Chỉ trích Điều *được dẫn chiếu* (Điều 21, Điều 19), thiếu Điều *dẫn chiếu* (Điều 20 K14, Điều 16 K2) | **LLM trích thiếu một bước nhảy.** Nội dung đúng: 7 triệu/hộ/tháng, Khu vực II; trường hợp được miễn đấu nối |
| cx_mh_06 | Trích Điều 11 K1 thay vì Điều 12 K1 | **LLM trích sai Điều.** Nội dung đúng (1/3 đề nghị, 2/3 dự). Quy chế kèm QĐ có số Điều trùng với QĐ, dễ nhầm |
| cx_mh_04, cx_vr_05 | Đúng Điều, thiếu hoặc thừa Khoản | Độ mịn trích dẫn. Nội dung đúng |
| cx_vr_02 | Thiếu Điều 1 K3 (điều thay mẫu 05/TNDN) | LLM trích thiếu. Nội dung đúng: giữ mẫu cũ, hiệu lực 17/3/2026 |
| cx_vr_03 | Trích "STT 5" thay vì Khoản 5; thiếu Điều 2 (hiệu lực) | Định dạng nhãn + trích thiếu. Nội dung đúng: đã bị bãi bỏ toàn bộ |
| cx_pp_02 | Khoản = 0: D ghi "Mục 1" vào trường article, gold để ở trường clause (article rỗng) | **Định dạng nhãn** (văn bản Hướng dẫn không có Điều). Nội dung đúng |

**Tổng hợp:**
- Router hụt: **0**.
- LLM sai nội dung: **khoảng 1** (cx_md_02 thiếu ý hiệu lực). Đây là kết quả tôi đọc tay sơ bộ, **chưa judge**.
- Mất điểm trích dẫn chủ yếu do:
  - **(1) quy ước nhãn phụ lục/Mục:** 5 câu, sửa được tất định;
  - **(2) LLM chỉ trích nguồn cuối, bỏ Điều dẫn chiếu hoặc Điều hiệu lực:** 6 câu, cần prompt "trích mọi Điều đã dùng, kể cả Điều dẫn chiếu và Điều hiệu lực" hoặc hậu xử lý theo dẫn chiếu;
  - **(3) 1 câu sai Điều.**
- Không thấy câu nào có nhãn gold đáng ngờ về nội dung. Quy ước "phụ lục gán Điều 1" hợp lý nhưng cần ghi vào hướng dẫn trích dẫn cho cả hai hệ.

## Request và token (ĐO THẬT)

| Lời gọi | Số câu | Token vào | Token ra (reasoning) | Thời gian |
|---|---|---|---|---|
| Router 1× danh mục | 31 | 23.874 | 13.742 (13.038) | 273 s |
| Pack 1 | 11 | 139.439 | 4.489 (2.360) | 124 s |
| Pack 2 | 13 | 123.659 | 13.796 (9.782) | 394 s |
| Pack 3 | 7 | – | – | 429, chưa chạy |

- Request thành công: 3. Cộng 4 lần thử lại bị 429.
- Tổng: 287k token vào, 32k token ra.
- Latency là của model free có reasoning và gộp lô, **không đại diện** cho latency sản phẩm.

## Đo thật vs ước tính
- **Đo thật:** score.py, router, token, thời gian.
- **Đọc tay, chưa judge:** "nội dung đúng".
- **Chưa có:** 7 câu treo.
