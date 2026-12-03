# Debate vòng 3 – Agent D: số đo không cần LLM và kiến trúc hội tụ

Ngày 2026-11-26.
- Code: `C:\AI\LegalRAG\experiments\D\r3_compare.py`. Không gọi LLM. Dùng 0/3 request free, $0.
- Kết quả: `C:\AI\LegalRAG\experiments\D\r3_report.json` và `pred_D_norm.jsonl`.
- Chấm bằng `score.py` bản đã sửa (lấy nhãn đầu).

## 1. Đính chính hai điểm trong C_round2

- **D không chuyển sang ToC ở v2.** Vòng 2, D đọc *nguyên văn bản* cho cả 68/68 câu, kể cả 33 câu có văn bản > 40k ký tự (tới ~99k token). C *suy luận* rằng "ToC sẽ kéo D xuống ở nửa bộ v2". Số đo thật cho thấy ngược lại (bảng §2).
- **Đồng ý với orchestrator:** bảng "Khoản 0,75 vs 0,28" ở vòng 2 so D với BM25 trần nên không hợp lệ. Bảng dưới đây so với pipeline thật của C.

## 2. Thí nghiệm (a): câu nào đọc nguyên văn bản thắng top-5 Điều (ĐO THẬT, pred có sẵn của cả hai)

Ngang bằng điều kiện: áp **cùng bộ chuẩn hóa trích dẫn của C** (`split_clause`, chép nguyên văn từ `exp3c_citenorm.py`) lên pred của D. Thêm 1 luật bỏ phần "(theo chú thích…)" trong số Điều. D **không** dùng bước "fill Khoản" của C.

| Nhóm câu | n | Điều cov: D_norm | Điều cov: C_norm | Khoản cov: D_norm | Khoản cov: C_norm |
|---|---|---|---|---|---|
| ALL | 68 | 0,971 | 0,978 | 0,907 | **0,951** |
| **Văn bản gold > 40k ký tự** | 33 | **0,985** | 0,970 | **0,955** | 0,924 |
| Văn bản gold ≤ 40k ký tự | 35 | 0,957 | **0,986** | 0,862 | **0,976** |
| VBHN (luật/NĐ hợp nhất) | 28 | 0,982 | 1,000 | 0,946 | 0,964 |
| Gold ≥ 2 Điều | 9 | 0,889 | 0,944 | 0,704 | **0,944** |

Từng câu chênh nhau (13 dòng chênh, trên 11 câu; chi tiết trong `r3_report.json`):

**D thắng, cả 3 câu đều thuộc văn bản dài:**
- nodoc_020 (13/VBHN-BXD, 155k ký tự): D chọn đúng Khoản 3; C trích Khoản 1.
- nodoc_031 (75/2026/NĐ-CP, 47k): D đúng Điều 4; C trích nhầm Điều 8.
- valid_025 (20/2026/TT-BTC, 54k): D đúng Khoản 6; C trích Khoản 2.

**C thắng, 7 câu.** Gần hết thuộc văn bản ngắn:
- **5 câu do D trích Điều mà không ghi Khoản (hoặc ghi "Điểm 1b"):** valid_001, valid_005, valid_007, nodoc_039, nodoc_041. Đây là lỗi *độ mịn trích dẫn*, sửa được tất định bằng chính bước "fill Khoản" của C hoặc bằng prompt.
- **1 câu router danh mục trả rỗng:** nodoc_029.
- **1 câu D trích "phần mở đầu" thay vì Điều 46:** valid_020.

**Kết luận (a):**
- Đọc nguyên văn bản thắng đo được ở **chọn Điều/Khoản trong văn bản dài** (3 câu, đều > 40k).
- Top-5 Điều thắng ở văn bản ngắn, nhưng chủ yếu vì *định dạng trích dẫn*, không phải vì thiếu thông tin.
- Tổng thể là **hòa** (lệch 1 câu ở mức Điều, 3 câu ở mức Khoản; n nhỏ).
- **Tôi nhận:** trên v2, chunk retrieval cấp Điều + dense **không thua** về độ chính xác.

## 3. Thí nghiệm (b): token/câu và latency từng câu

**Mô hình latency** khớp từ **128 lời gọi trả phí, 1 câu/lời gọi, không gộp lô** ở vòng 1 (gemini-3.1-flash-lite, input 196–23.276 token). Phần dư có độ lệch chuẩn 0,76 s.

`wall_s ≈ 1,80 + 0,0737 × (token vào / 1000) + 5,59 × (token ra / 1000)`

Dùng mô hình này, giả định 250 token ra:

| | Token vào/câu | Wall-clock ước tính | TTFT ước tính (= wall − thời gian sinh token ra) | Chi phí/câu, gemini-3.1-flash-lite, không cache |
|---|---|---|---|---|
| C top-5 Điều | 2,1k (C đo) | 3,35 s | ~2,0 s | ~$0,0009 |
| D nguyên văn bản, p50 | 11,9k (đo) | 4,07 s | ~2,7 s | ~$0,0034 |
| D nguyên văn bản, p90 | 47,6k (đo) | 6,7 s* | ~5,3 s* | ~$0,012 |
| D nguyên văn bản, max | 98,7k (đo) | 10,5 s* | ~9,1 s* | ~$0,025 |
| D trung bình | 19,1k | – | – | ~$0,0051 (khi cache trúng ~$0,0009) |

\* Ngoại suy vượt vùng dữ liệu (> 23k token): **ƯỚC TÍNH**. Token là **ĐO THẬT**. Wall-clock, TTFT và chi phí là **ƯỚC TÍNH** từ mô hình khớp trên số đo thật.

**Kết luận (b):**
- D đắt hơn **~5,7×** tiền LLM khi trung bình không cache.
- D chậm hơn **~+0,7 s ở p50** và **~+3,4 s ở p90** trước token đầu tiên.
- Tuyệt đối thì nhỏ: 1.000 câu/ngày ≈ $0,9 (C) so với $5,1 (D). Nhưng không có lợi ích độ chính xác tương xứng **cho câu phổ thông**.

## 4. Thí nghiệm (c): router 2 tầng ở kho thật ×1

BM25 (tokenizer của C) trên dòng danh mục của D. Câu hỏi: 53 câu không có số hiệu nằm trong kho (41 no_doc + 12 validity).

| k | 1 | 3 | 5 | 10 | 20 | 30 |
|---|---|---|---|---|---|---|
| recall@k (53 câu) | 48 | 51 | 51 | **52** | 52 | 52 |
| recall@k (41 no_doc) | 37 | 39 | 39 | **40** | 40 | 40 |

- Tầng 1 lấy top-10 dòng danh mục (≈ 3,4k ký tự) đã đạt trần **52/53**, bằng router LLM đọc cả danh mục (52/53 ở vòng 2).
- Vậy ở kho thật, tầng 2 bằng LLM chỉ cần đọc ~10 dòng. Bước này **chưa đo** để giữ quota.
- Dense cấp Điều của C đạt doc@1 0,99, không cần LLM, nên **router danh mục không cần nằm trên đường chính**. Nó chỉ đáng giữ làm fallback, cho câu so sánh nhiều văn bản hoặc khi điểm dense thấp.

## 5. Kiến trúc HỘI TỤ đề xuất (D ký được)

**Ingest** (Container, mỗi lần một văn bản, idempotent theo content_hash):
- Parser cấu trúc dùng chung: Chương/Mục/Điều/Khoản/Điểm, Phụ lục, văn bản con, chú thích VBHN. Xuất JSON lên R2.
- Ghi D1:
  - `documents`: số hiệu, loại, cơ quan, ngày, status, trích yếu, **header card** (trích yếu + căn cứ + khối "được sửa đổi bởi" của VBHN + Điều hiệu lực).
  - `articles`.
  - `relations` (regex: sửa đổi/thay thế/bãi bỏ/hợp nhất/căn cứ).
  - FTS5 trên danh mục.
- Ghi **Vectorize** cho embedding cấp Điều (qwen3-embedding-8b), có prefix ngữ cảnh. *(của C)*
- Không dùng GraphRAG, không JEPA, không fine-tune kiến thức, không tự host KV-cache.

**Query (Worker):**
1. Regex số hiệu / "Điều N" → lọc theo văn bản. *(cả hai)*
2. Dense top-5 Điều (trong văn bản đã lọc, hoặc toàn kho). *(của C)*
   - Fallback khi điểm dense thấp hoặc câu so sánh nhiều văn bản: FTS5 top-10 danh mục → LLM chọn văn bản. *(của D, đã đo recall@10 = 52/53)*
3. Mở rộng theo `relations`: bản thay thế / VBHN / cảnh báo sửa đổi. *(cả hai)*
4. Context = top-5 Điều **+ header card của văn bản**. *(của D)* Header card xử lý loại câu như valid_020: câu hỏi dựa vào phần đầu VBHN mà Điều-chunk không chứa.
5. LLM trả JSON {answer, citations, quote}. Sau đó hậu xử lý tất định:
   - chuẩn hóa trích dẫn (split_clause của C + art_clean của D),
   - fill Khoản (C),
   - **kiểm quote theo đoạn và kiểm Điều/Khoản có tồn tại** (D).
6. **Nâng cấp sang đọc nguyên văn bản (của D)** cho một phần nhỏ câu hỏi, giới hạn ~100k token, dùng prompt cache. Kích hoạt khi:
   - (i) validator ở bước 5 thất bại, **hoặc**
   - (ii) top-5 Điều rải trên ≥ 3 Điều của cùng một văn bản dài mà điểm sát nhau (độ tin cậy thấp), **hoặc**
   - (iii) câu hỏi liệt kê/tổng hợp toàn văn bản ("những … nào", "so sánh", "tất cả").

   Đây là chỗ D thắng đo được (3/3 câu văn bản dài). Ngưỡng kích hoạt và tỉ lệ nâng cấp **chưa đo**: việc đầu tiên khi có ngân sách.

   Ước tính: nếu 15% câu bị nâng cấp, chi phí trung bình ≈ 0,85 × $0,0009 + 0,15 × $0,006 ≈ **$0,0017/câu** (ước tính).
7. Phát hiện văn bản mới: Cron → RSS Công báo → Queue → ingest → `relations` → thông báo. Thêm 1 văn bản = parse + embed khoảng 20 Điều + upsert. Không có bước rebuild toàn cục. *(cả hai)*

**Còn để ngỏ, cần đo, không phải bất đồng:**
- Trigger (ii)/(iii) và tỉ lệ nâng cấp.
- TTFT thật, 1 câu/lời gọi, trên model trả phí.
- Có cần tầng 2 LLM của router fallback hay BM25 top-1 với khoảng cách điểm là đủ.

## 6. Đo thật vs ước tính

**ĐO THẬT** (không gọi LLM ở vòng này):
- Bảng §2 (pred của D vòng 2 và pred của C vòng 2, chấm lại bằng score.py đã sửa, cùng bộ chuẩn hóa).
- Danh sách 11 câu chênh.
- Token vào/câu của D.
- Recall router 2 tầng ở ×1.
- Hệ số mô hình latency, khớp trên 128 lời gọi trả phí thật.

**ƯỚC TÍNH:**
- Wall-clock/TTFT theo mô hình, đặc biệt phần ngoại suy > 23k token.
- Chi phí theo giá gemini-3.1-flash-lite.
- Tỉ lệ nâng cấp 15%.
- Bước tầng 2 LLM chọn trong top-10.

**Giới hạn:**
- n = 68; mỗi câu ≈ 1,5 điểm.
- Pred của cả hai bên sinh theo lô (D: pack theo văn bản; C: 6 câu/lô).
- Chưa judge câu trả lời.
- Thắng ở văn bản dài chỉ dựa trên 3 câu, nên là bằng chứng gợi ý, chưa đủ chắc.

## Nguồn
- Số liệu: `experiments/D/r3_report.json`; pred: `experiments/D/pred_D*.jsonl`, `experiments/C/exp3_pred_denseR_llm*.jsonl`.
- Chuẩn hóa trích dẫn của C: `experiments/C/exp3c_citenorm.py` (chép hàm, không import, để tránh ghi đè file của C).
- Các nguồn paper: D_round1.md và D_round2.md (LaRA 2502.09977, NoLiMa 2502.05167, Pi-Serini 2605.10848, GraphRAG 2404.16130, LightRAG 2410.05779, RAG vs GraphRAG 2502.11371, LLM-JEPA 2509.14252, DSI++ 2212.09744).
- Prompt caching: https://openrouter.ai/docs/guides/best-practices/prompt-caching
