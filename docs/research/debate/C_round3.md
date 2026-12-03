# Debate vòng 3 — Agent C: số đo không-LLM và kiến trúc hội tụ

Ngày: 2026-11-26.

Code trong `experiments/C/`:
- `exp6_compare.py`: so từng câu C và D bằng score.py đã sửa.
- `exp7_relations.py`: bảng relations bằng regex.
- `exp8_latency.py`, `exp8b_embed_providers.py`: latency từng câu.
- `exp9_context.py`: độ đủ ngữ cảnh.
- `exp10_fixcheck.py`: 1 lần gọi LLM free để xác nhận.

Chi phí vòng này:
- Trả phí **0,00021 USD**, chỉ cho embedding (`total_usage` 4,925173 → 4,925378).
- **1 request LLM free.**

## 0. Nhận lại những gì đã bị bác

- **Tôi rút lập luận "D tụt ở văn bản > 40k".** D đọc nguyên văn bản tới khoảng 99k token và đúng Điều 33/33. Tính lại bằng score.py mới, nhóm văn bản > 40k: D đúng Điều 1,000, C 0,970.
- **Độ chính xác hai bên ngang nhau.** Toàn bộ 68 câu, mức văn bản + Điều: C 0,985 và D 0,985. Mức + Khoản: C 0,971 (có chuẩn hóa) hoặc 0,941 (thô), D 0,926.
- **Khác biệt còn lại là chi phí và latency, không phải độ chính xác.**

## 1. (c) Câu C sai mà D đúng, và ngược lại (ĐO THẬT, score.py mới)

| Câu | Bên đúng | Nguyên nhân |
|---|---|---|
| nodoc_031 (75/2026/NĐ-CP, văn bản 47k ký tự) | D | **Lỗi retrieval có cấu trúc.** Dense xếp Điều 8 (ngoại lệ) lên đầu. Nhưng gold là Điều 4 Khoản 2, câu "không tăng kinh phí… **trừ trường hợp quy định tại Điều 8**". Điều 4 trỏ tới Điều 8, mà top-5 không lấy được Điều trỏ ngược. Đọc nguyên văn bản thì tự có cả hai. |
| nodoc_020 (13/VBHN-BXD Điều 30) | D (mức Khoản) | **Lỗi cắt ngữ cảnh của chính tôi.** Điều 30 = chunk 2.822 ký tự + chunk Khoản 3 dài 372 ký tự. Trần 3.000 ký tự/Điều đã cắt đúng Khoản 3. |
| nodoc_029 | C | Router danh mục của D trả rỗng. |
| nodoc_039, nodoc_041, valid_005, valid_027 | C (mức Khoản) | D trích đúng Điều nhưng thiếu hoặc sai Khoản. |

Hai lỗi của C đều sửa được tất định, và **không cần đọc nguyên văn bản** (xem §2).

## 2. Độ đủ ngữ cảnh: không cần LLM, mà vẫn so đúng trade-off giữa C và D (ĐO THẬT)

Với mỗi câu v2, kiểm tra **mọi** đoạn `source_excerpt` của gold (nguyên văn từ docx) có nằm trong ngữ cảnh đưa cho LLM hay không. Đây là trần trên của độ chính xác. Cả hai bên dùng chung một model trả lời, nên đây là phép đo công bằng nhất mà không tốn request.

| Chính sách ngữ cảnh | Đủ ngữ cảnh | Token vào/câu, TB (ước tính 3,0 ký tự/token) | Ký tự p50 / p90 | Câu thiếu |
|---|---|---|---|---|
| top-5 Điều, mỗi Điều ≤ 3.000 ký tự (cấu hình C đã chạy ở vòng 2) | 64/68 | 2,0k | 5,5k / 10,2k | nodoc_020, nodoc_031, valid_025, valid_026 |
| top-5, chunk xếp theo thứ hạng retrieval, ≤ 6.000 ký tự/Điều | 66/68 | 2,5k | 7,2k / 13,7k | nodoc_031, valid_026 |
| + mở rộng dẫn chiếu nội văn bản (Điều được top-3 dẫn chiếu, Điều trỏ tới top-1; tối đa +3) | 67/68 | 3,1k | 8,3k / 16,9k | valid_026 |
| **+ đính chú thích VBHN `[n]` mà ngữ cảnh có đánh dấu** | **68/68** | **3,3k** | 9,0k / 17,8k | – |
| Nguyên văn bản top-1 (kiểu D) | 67/68 | **19,1k** | 36,3k / 156,3k | nodoc_005 (câu cần 2 văn bản) |

**Xác nhận bằng LLM** (`exp10`, 1 request free, nemotron-ultra): trả lời lại 4 câu có ngữ cảnh đổi.
- nodoc_031: nay trích đúng Điều 4 Khoản 2.
- valid_025, valid_026: vẫn đúng.
- nodoc_020: vẫn sai Khoản. Khoản 3 đã nằm trong ngữ cảnh, nhưng muốn hiểu nó phải biết "đối tượng khoản 2–4 Điều 76 Luật Nhà ở", tức là lỗi suy luận.
- **Dự phóng** (n=4 câu chạy lại, không phải chạy lại cả 68): C đúng Điều 68/68.

⚠️ **Rủi ro overfit:** 3 quy tắc sửa (thứ tự theo thứ hạng, dẫn chiếu, chú thích) được tìm ra từ lỗi trên chính v2. Chúng là quy tắc cấu trúc chung (01_document_structure §8 đã khuyến nghị tách footnote VBHN), nhưng vẫn cần kiểm trên tập câu hỏi giữ lại riêng.

**Kết luận số:** ở cùng mức đủ ngữ cảnh (68/68 so với 67/68), ngữ cảnh có cấu trúc của C nhỏ hơn đọc nguyên văn bản khoảng **6×** về trung bình và khoảng **9×** ở p90.

## 3. (a) Bảng relations bằng regex trên 27 câu validity (ĐO THẬT)

Dựng bảng: 108 văn bản trong 1,07 s, ra 1.411 dòng quan hệ, 93/108 văn bản có quan hệ.
- **Recall** (số hiệu và ngày mà ground_truth nêu có nằm trong bảng của văn bản gold hay không):
  - Số hiệu 50/51, ngày 40/40.
  - **26/27 câu đủ mọi dữ kiện.**
  - Sót 1: valid_025, NĐ 218/2013 chỉ xuất hiện như mô tả của TT bị thay thế.
- Lần đầu chỉ đạt 20/27. Hai quy tắc nâng lên 26/27:
  - Tiêu đề Điều hoặc câu kết thúc bằng ":" thì danh sách a)/1./- bên dưới kế thừa loại quan hệ.
  - Lấy số hiệu đầu tiên của mỗi mục danh sách.
  - "Kể từ ngày ký" được quy về ngày ký trong header.
- **Precision** (tự kiểm tay 20 dòng `repeals/replaces` chọn ngẫu nhiên, seed 1): **11/20 đúng (≈ 55%)**. Ba loại lỗi:
  - (i) Chú thích VBHN "Cụm từ X được thay thế bằng Y theo Luật Z" là sửa câu chữ, không phải thay thế văn bản. Gặp 5/20.
  - (ii) Sai chiều. Ví dụ "Thông tư 03/2026 **bãi bỏ** một số văn bản" bị ghi thành "bị bãi bỏ".
  - (iii) Mục danh sách thừa kế nhầm loại quan hệ, hoặc lôi theo số hiệu trong phần mô tả.
- **Hệ quả cho thiết kế (cả C và D):**
  - Bảng regex đủ tốt để **gắn ngữ cảnh và cảnh báo** ("Điều này có thể đã bị sửa đổi/bãi bỏ bởi X", kèm dòng nguồn).
  - **Không đủ để tự động đánh dấu "hết hiệu lực".**
  - Cần thêm: phân loại "cụm từ được thay thế", quy tắc chiều theo vị trí số hiệu so với động từ, rồi đối chiếu vbpl.vn hoặc hàng chờ duyệt.
  - Có thể dùng 1 lần gọi LLM nhỏ mỗi văn bản, chỉ trên Điều "Hiệu lực thi hành" (≈ 1–2k token), để xác minh. Phần này chưa đo.

## 4. (b) Latency từng câu, không gộp lô (ĐO THẬT trên máy dev, mạng nhà)

| Bước | p50 | p95 / max |
|---|---|---|
| Embed câu hỏi qwen3-embedding-8b qua OpenRouter (68 lần gọi tuần tự) | **3,35 s** | 8,0 s / 10,9 s |
| Router + dense top-50 + dựng ngữ cảnh top-5 (numpy, 2.060 chunk) | 8,9 ms | 15 ms |
| RTT tới OpenRouter (GET /key, để so) | 0,35 s | – |
| Embed qua model khác (mỗi model 10 lần, chỉ đo latency) | qwen3-4b 1,6 s; bge-m3 1,37 s; text-embedding-3-small 1,38 s; gemini-embedding-001 2,4 s | |

**Tự phản biện:** vòng 1 đo embed p50 0,39 s, hôm nay là 3,35 s. Latency embedding qua OpenRouter **dao động mạnh** và đang là bước chậm nhất của tôi. Giảm thiểu:
1. Chạy FTS5 (ms) song song với embed. Có số hiệu, hoặc FTS có khoảng cách điểm rõ, thì không chờ embed.
2. Đặt timeout embed khoảng 1 s, quá thì rơi về lexical.
3. Nếu người dùng cho phép ngoại lệ "embedding qua OpenRouter": bge-m3 trên Workers AI cùng edge. Chưa đo.

**TTFT end-to-end, ƯỚC TÍNH** với `google/gemini-3.1-flash-lite` trả phí ($0,25/M vào, $1,5/M ra; prefill giả định ~3–5k token/s, chưa đo; RTT 0,35 s đo được):
- **C:**
  - Có số hiệu: 0 embed + prefill 3,3k ≈ 0,4–1,0 s.
  - Không số hiệu: + embed 0,4–3,4 s, ra **≈ 0,8–4,4 s**.
- **D:**
  - Có số hiệu: prefill 19k TB / 52k p90 ≈ 1–3 s (p90 tới khoảng 5–10 s).
  - Không số hiệu: + router 2 tầng (FTS + 1 lần gọi LLM 6,8k token; D đo router 1,8–3,5 s). TTFT **≈ 3–7 s**, đuôi p90 dài hơn.
- Chi phí LLM mỗi câu: C ≈ 3,3k vào + 0,5k ra ≈ **$0,0016**. D ≈ 19k + 6,8k + 0,5k ≈ **$0,007**. Gấp khoảng 4×, khớp ước tính của D ($0,005–0,007).

## 5. Kiến trúc hội tụ đề xuất (cả hai bên ký được)

**Ingest** (Cron RSS Công báo → Queue → Container; tất định; 0 LLM bắt buộc):
1. Parse docx/HTML thành cây Văn bản > Chương > Mục > Điều > Khoản > Điểm, có văn bản con (QĐ + Quy chế kèm theo). Chú thích VBHN `[n]` được gắn vào Điều chứa đánh dấu. JSON lưu R2. *(chung)*
2. D1:
   - `documents`: danh mục gồm số hiệu, loại, cơ quan, ngày, trích yếu, status. *(D)*
   - `nodes`: Điều/Khoản cùng text, `xrefs` nội văn bản, footnotes. *(C+D)*
   - `relations`: regex, có `zone`, chiều, dòng nguồn, `verified=false`. *(chung; precision đo ≈ 55% nên chưa tự đánh dấu hết hiệu lực)*
   - FTS5 trên danh mục + tiêu đề Điều + thân Điều. *(D tầng 1 + C lexical)*
3. Vectorize: embedding chunk cấp Điều có prefix ngữ cảnh. Khoảng 20 chunk/văn bản, ≈ $0,00005/văn bản. *(C)*

**Query** (Worker):
1. Regex số hiệu / "Điều N" / tên luật → tra thẳng, không gọi LLM. *(chung)*
2. Không có số hiệu: FTS5 (ms) song song với dense (Vectorize, timeout embed khoảng 1 s), gộp theo văn bản và Điều. *(C; FTS là tầng 1 router của D)*
   - Độ tin cậy thấp (khoảng cách điểm nhỏ, hoặc câu hỏi mơ hồ như "của thành phố"): gọi **router LLM trên top-30 danh mục** *(D)*, hoặc hỏi lại người dùng.
3. Ngữ cảnh mặc định: **top-5 Điều theo thứ hạng + dẫn chiếu nội văn bản + chú thích VBHN + header văn bản** (≈ 3,3k token, đủ ngữ cảnh 68/68). *(C, sửa sau phân tích lỗi của D)*
   - **Đọc nguyên văn bản** *(D)* khi: văn bản ngắn (≤ ~8k token, chênh chi phí không đáng kể), câu hỏi ở mức văn bản ("hợp nhất những văn bản nào", "quy định những gì"), hoặc độ tin cậy retrieval thấp.
4. Gắn `relations` liên quan dưới dạng cảnh báo hiệu lực, kèm dòng nguồn. *(chung)*
5. LLM trả JSON gồm answer, citations, quote.
   - Kiểm quote nguyên văn tất định. *(D)*
   - Chuẩn hóa citation: "Khoản 1, Điểm b"; "(theo chú thích…)". *(C + D)*
   - Sai thì gọi lại 1 lần.

**Không dùng:**
- GraphRAG kiểu LLM-entity (đo vòng 2: index đắt 40–300×, khoảng 40 lần gọi LLM mỗi văn bản mới, r@5 0,75 so với 1,00).
- JEPA.

**Tham số còn mở, chốt bằng đo đạc:**
- Ngưỡng "đọc nguyên văn bản". Cần một tập câu hỏi giữ lại (không dùng v2 để chỉnh), chạy cùng model trả phí, từng câu một, đo TTFT.
- Latency embedding: OpenRouter so với edge.

## 6. Đo thật vs ước tính

| Mục | Trạng thái |
|---|---|
| So từng câu C/D, tách theo độ dài văn bản (score.py mới) | ĐO THẬT |
| Độ đủ ngữ cảnh 5 chính sách, token/ký tự ngữ cảnh | ĐO THẬT (token = ký tự / 3,0, tỉ lệ đo ở vòng 2) |
| 4 câu chạy lại bằng LLM | ĐO THẬT (n=4); "68/68 Điều" là DỰ PHÓNG, chưa chạy lại cả bộ |
| Relations recall 26/27, 50/51, 40/40 | ĐO THẬT; quy tắc chỉnh trên chính 27 câu này nên có rủi ro overfit |
| Relations precision ≈ 55% | ĐO THẬT bằng kiểm tay mẫu 20 dòng (khoảng tin cậy rộng) |
| Latency embed, search, RTT | ĐO THẬT (máy dev, không phải Cloudflare edge) |
| TTFT, chi phí mỗi câu theo gemini-3.1-flash-lite | ƯỚC TÍNH (giả định tốc độ prefill) |
| Latency D1 FTS5 / Vectorize / Workers AI | CHƯA ĐO |

## Nguồn
- Vòng 1–2: `C_round1.md`, `C_round2.md`, `D_round1.md`, `D_round2.md`.
- 01_document_structure.md §4, §8 (footnote VBHN, quan hệ hiệu lực).
- Giá: OpenRouter `/api/v1/models` (2026-11-26).
- D1 FTS5: https://developers.cloudflare.com/d1/reference/sql-statements ; Vectorize: https://developers.cloudflare.com/vectorize/platform/limits
- OpenRouter prompt caching: https://openrouter.ai/docs/guides/best-practices/prompt-caching
