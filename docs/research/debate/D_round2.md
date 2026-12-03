# Debate vòng 2 – Agent D: đọc nguyên văn bản, không chunk retrieval

Ngày 2026-11-26.
- Code: `C:\AI\LegalRAG\experiments\D\nav2.py`.
- Dữ liệu đo thô: `route_{1,5,10}x.json`, `answers.json`, `pred_D.jsonl`, `pred_C_bm25.jsonl`, `round2_report.json` (cùng thư mục).
- Chấm điểm: `scripts/eval/score.py` trên `legal_benchmark_v2.jsonl` (68 câu: 41 no_doc_number, 27 validity).

## 0. Kết quả chính (ĐO THẬT)

| Hệ | Category | n | Trích đúng văn bản | Trích đúng văn bản + Điều | + Khoản |
|---|---|---|---|---|---|
| **D: router danh mục + đọc nguyên văn bản** | no_doc_number | 41 | 0,976 | **0,976** | 0,634 |
| | validity | 27 | 1,000 | **0,963** | 0,926 |
| | ALL | 68 | 0,985 | **0,971** (cov 0,956) | 0,750 |
| C: BM25 cấp Điều (code `exp1_bm25.py` của C, chạy nguyên trạng). Top-1 coi như trích dẫn, không có LLM | no_doc_number | 41 | 1,000 | 0,829 | 0,146 |
| | validity | 27 | 1,000 | 0,815 | 0,481 |
| | ALL | 68 | 1,000 | 0,824 | 0,279 |
| C: trần recall Điều@10 của BM25 (mức tối đa LLM đọc top-10 có thể trích đúng) | ALL | 68 | – | 0,949 | – |

Ghi chú:
- Model: `nvidia/nemotron-3-ultra-550b-a55b:free` (model chung). Không dùng model trả phí.
- Với D, `retrieved_refs` = các Điều đã trích + văn bản đã đọc. D đọc **cả văn bản**, nên recall@k của D không so trực tiếp được với retrieval. Chỉ số so sánh là **citation**.

## 1. Thiết lập và những điều cần nói rõ

**Pipeline.**
- 15/68 câu có số hiệu nằm trong kho: resolve bằng regex, không cần LLM.
- 53 câu còn lại: LLM chọn ≤2 văn bản từ danh mục. Danh mục mỗi văn bản một dòng: số hiệu | ngày | tên | các Điều chính. 108 dòng = 36,7k ký tự.
- Đọc **nguyên** văn bản đã chọn, trả JSON {answer, citations, quote}.

**Gộp lô để tiết kiệm quota.** Quota free chỉ 50 request/ngày và dùng chung với C. Vì vậy:
- Router: 53 câu hỏi trong **1 lời gọi** cho mỗi kích thước danh mục.
- Trả lời: câu hỏi gom theo văn bản thành **11 pack** (≤170k ký tự/pack, mỗi pack chứa 1–4 văn bản).

Gộp lô **khó hơn** triển khai thật vì context có thêm văn bản gây nhiễu. Vì vậy đây là cận dưới về độ chính xác. Cái giá là latency theo từng câu không đo được (xem §5).

**Câu trả lời chưa được judge**, chỉ chấm citation qua score.py.

**Quote kiểm chứng tự động:**
- 54/68 khớp nguyên văn với `quote[:80]`.
- 63/68 khi tách theo "…" (model hay nối nhiều đoạn).
- 5 câu còn lại là diễn đạt lại. Validator tất định bắt được đúng những câu này.

## 2. Thí nghiệm 4a: end-to-end trên v2

- **Sai Điều: 2/68 câu.**
  - nodoc_029: router trả rỗng (lỗi router duy nhất).
  - valid_020: model trích "Phần mở đầu" thay vì Điều 46.
- **Sai định dạng: 1 câu.** valid_011 ghi "Điều 5 (theo Chú thích [6])", nên score.py đọc ra số 6. Lỗi này sửa được bằng chuẩn hóa citation.
- **Thiếu một ref phụ: 1 câu.** valid_006 thiếu "Điều 2 Khoản 1".
- **Văn bản dài không làm giảm độ chính xác** (đây là phản biện NoLiMa của C và của chính tôi ở vòng 1). Tách theo kích thước văn bản được đọc:

| Kích thước văn bản được đọc | n | D trích Điều đúng | D + Khoản | C-BM25 Điều@1 | C-BM25 Điều@10 |
|---|---|---|---|---|---|
| ≤ 40k ký tự | 35 | 0,943 | 0,743 | 0,814 | 0,986 |
| **> 40k ký tự** (VBHN Luật, NĐ 74/2026…, tới ~99k token) | 33 | **1,000** | 0,758 | 0,727 | **0,909** |

  Ở nhóm văn bản dài, chunk retrieval **đánh rơi Điều**: 3/33 câu không có Điều đúng ngay cả trong top-10. Đọc nguyên văn bản thì trúng 33/33. Đây là nơi hai hướng khác nhau rõ nhất.
- **Token đo thật:**
  - Router: danh mục 108 dòng = 24.247 token (tokenizer nemotron, 1,51 ký tự/token cho dòng tiêu đề IN HOA).
  - Trả lời: 655k token vào, 44k ra cho 68 câu.
  - Văn bản thân: 3,3 ký tự/token.
  - Nếu triển khai 1 câu/lần gọi: token vào bước trả lời p50 11,9k, p90 47,6k, max 98,7k, trung bình 19,1k.

## 3. Thí nghiệm 4b: mở rộng router danh mục (×5, ×10)

**Cách tạo kho giả.** Thêm (m−1) bản **giả gần trùng** cho mỗi văn bản thật:
- Văn bản có tên tỉnh: đổi sang tỉnh khác, cùng năm.
- Văn bản không có tên tỉnh: giữ nguyên tên và các Điều, đổi sang năm cũ hơn (2015–2025) và số hiệu khác. Mô phỏng các bản cũ đã bị thay thế.

Nhiễu này **khó hơn** tăng trưởng thật, vì văn bản mới thật phần lớn khác chủ đề. Thứ tự danh mục được xáo trộn.

| Danh mục | Số dòng | Token vào/lời gọi | LLM top-1 | LLM top-2 | BM25 trên danh mục | BM25 + "mới nhất thắng khi bằng điểm" | BM25 shortlist recall@30 |
|---|---|---|---|---|---|---|---|
| ×1 | 108 | 24.247 | **52/53** | 52/53 | 48/53 | 48/53 | – |
| ×5 | 540 | 112.612 | **50/53** | 51/53 | 19/53 | 45/53 | 52/53 |
| ×10 | 1.080 | 223.112 | **49/53** | 50/53 | 11/53 | 45/53 | 51/53 |

- **Độ chính xác của router LLM gần như giữ nguyên** (52 → 50 → 49). Các lỗi:
  - nodoc_026/027: nhầm giữa hai NĐ hàng không thật.
  - nodoc_037: câu hỏi ghi "của thành phố" mà không nói thành phố nào, nên mơ hồ thật khi có bản giả khác tỉnh.
  - nodoc_034: nhầm giữa các Nghị quyết.
  - valid_013: chọn bản giả năm cũ, dù đã dặn ưu tiên văn bản mới nhất.
- **Nhưng chi phí tăng tuyến tính:** 24k → 113k → 223k token mỗi câu. Quy đổi theo giá gemini-3.1-flash-lite: $0,006 → $0,028 → $0,056 mỗi câu khi không cache, khoảng 1/10 khi cache trúng. Latency (model free, có reasoning): 255 → 263 → 364 s cho lô 53 câu.
- **Tôi nhận điểm này: router "đọc cả danh mục" không mở rộng được về chi phí** khi vượt ~500 văn bản. Bản mở rộng được là router 2 tầng: FTS5/BM25 trên danh mục lấy top-30 (khoảng 10k ký tự, khoảng 6,8k token, chi phí cố định) rồi LLM chọn. Recall@30 đo thật: 51/53 ở ×10. Vậy độ chính xác của bước 2 bị chặn trên ở 51/53 với cỡ kho đó.
  - Bước "LLM chọn trong 30 dòng" **chưa đo** (hết quota).
  - Tầng 1 chính là thành phần lexical của C, nhưng **ở cấp văn bản** (1 dòng/văn bản), không phải chunk thân văn bản.

## 4. Thí nghiệm 4c: phản biện có số liệu với C

1. **"Kho ≈ 1,1M token nên long-context/CAG không khả thi" là đánh vào hình nộm.** Tôi chưa bao giờ đề xuất nhét cả kho vào context. Tôi đọc **từng văn bản** sau khi đã chọn văn bản. Đo thật trên v2: 19k token trung bình, p90 47,6k, max 98,7k mỗi câu. Văn bản dài nhất vẫn cho 33/33 Điều đúng.
2. **Điều@1 thấp của retrieval là có thật trên v2, chứ không chỉ do nhãn mơ hồ của bộ 25 câu.** BM25 của C cho Điều@1 0,772 trên toàn bộ 68 câu và 0,727 ở nhóm văn bản dài. Trần Điều@10 là 0,949: dù LLM của C đọc top-10 hoàn hảo cũng không vượt 0,949. D trích đúng 0,971. Ở nhóm > 40k ký tự, trần của C là 0,909, còn D đạt 1,000.
   - **Chưa đo:** hybrid + dense của C trên v2 (embedding trả phí, nên tôi không chạy), và LLM thật của C đọc top-10. C nên báo hai số này. Trần recall@10 là cận trên chứ không phải điểm.
3. **Cấp Khoản:** D 0,75 so với BM25 top-1 0,28. Đọc nguyên Điều trong ngữ cảnh văn bản giúp chỉ đúng Khoản. Chunk tách theo Khoản thì cắt mất phần dẫn nhập.

**Nhượng bộ (đo thật):**
- BM25 của C định vị **văn bản** rất tốt: doc@1 0,993 trên v2, gần như $0 và vài ms. Router LLM của tôi đạt 52/53 ở ×1, không tốt hơn mà chỉ đắt hơn.
- Ở kho 108 văn bản, cách định tuyến hợp lý nhất là **lexical trước**. LLM chỉ dùng khi lexical không chắc.

## 5. Latency và chi phí

**Latency.** Model free có reasoning (nemotron free) đo được:
- Lời gọi router: 255–364 s cho lô 53 câu.
- Mỗi pack trả lời: 30–282 s (1–17 câu, ~50k token).

Các số này **không đại diện cho production** (free tier, reasoning ẩn 1–17k token). Tôi không chạy probe từng câu để chừa quota cho C. Số latency đại diện vẫn là số vòng 1 (Gemini 3.1 Flash Lite, trả phí): **p50 4,1 s** cho 1 câu đọc nguyên văn bản (~12,5k token). Với văn bản 50–100k token, thời gian prefill sẽ tăng (ước tính 2–5× theo số token). Cần đo bằng model trả phí.

**Chi phí mỗi câu khi triển khai, quy đổi theo giá gemini-3.1-flash-lite** ($0,25/M vào, $0,025/M khi cache trúng, $1,5/M ra):

| Bước | Không cache | Cache trúng |
|---|---|---|
| Trả lời (19k token vào trung bình) | $0,0051 | $0,0008 |
| Router 2 tầng (khoảng 6,8k token) | $0,0017 | – |
| Router cả danh mục ×1 | $0,006 | $0,0006 |
| Router cả danh mục ×10 | $0,056 | $0,0056 |

Tổng theo đường đề xuất: **khoảng $0,005–0,007/câu**, so với ước tính của C là $0,001–0,005. Đọc nguyên văn bản đắt hơn chừng **1,5–5 lần** tiền LLM. Đổi lại được +2,2 điểm trích Điều so với trần top-10 của C, và +9 điểm ở văn bản dài (cùng n nhỏ, xem §7).

**Tiêu thụ vòng 2 (đo thật):** $0 credit trả phí. 15 request free (lần router đầu bị hỏng vì reasoning ăn hết 16k max_tokens). Tổng khoảng 1,04M token vào và 104k ra. Quy đổi theo giá gemini-3.1-flash-lite ≈ $0,42 (ước tính, tokenizer khác nhau).

**Build lại tăng dần:** không đổi so với vòng 1. Thêm văn bản = parse (parse cả kho 2,9 s) + 1 dòng danh mục/FTS + các dòng quan hệ. Không có bước embed.

## 6. Kiến trúc cập nhật sau vòng 2 (hướng hội tụ có điều kiện)

1. **Router văn bản:**
   - Regex số hiệu, hoặc
   - D1 FTS5/BM25 trên danh mục (tên + tiêu đề Điều; có thể thêm thân văn bản ở cấp văn bản) → top-30 → lọc hiệu lực (`relations`, status) → LLM chọn ≤2. Bước LLM có thể bỏ khi BM25 có khoảng cách điểm rõ.
2. **Đọc:** **nguyên văn bản** khi ≤ ngưỡng token (đề xuất ~100k token, vì v2 cho 33/33 tới 99k). Văn bản lớn hơn: mục lục → node.
3. **Trích dẫn:** chuẩn hóa citation (bỏ "(theo chú thích…)"). Kiểm quote theo từng đoạn tách bởi "…".

So với C, khác nhau còn lại **duy nhất ở bước 2**: đưa top-10 Điều hay nguyên văn bản vào context. Đây là trade-off đo được: +độ chính xác Điều/Khoản, đổi lấy 1,5–5 lần token.

**Đề xuất phép thử quyết định cho vòng 3** (cần ~$0,5 trả phí hoặc ~25 request free): cùng model, cùng router, trên v2 so sánh context = top-10 Điều (C) với nguyên văn bản (D). Đo citation, judge và TTFT.

## 7. Đo thật vs ước tính

**ĐO THẬT:**
- score.py của D và của C-BM25 (code C chạy nguyên trạng) trên v2: 68/68 câu.
- Router LLM ở ×1, ×5, ×10 (n=53 mỗi mức, gộp 1 lô).
- BM25 trên danh mục, có và không có tie-break; recall@10/30/50.
- Token vào/ra và thời gian mỗi lời gọi.
- Tỉ lệ ký tự/token của nemotron. Tách điểm theo kích thước văn bản. Kiểm quote.

**MÔ PHỎNG:** kho ×5/×10 là danh mục giả gần trùng, chỉ có dòng danh mục, không có thân văn bản. Vì vậy không đo được C-BM25 cấp chunk ở ×10.

**ƯỚC TÍNH:**
- Chi phí theo giá gemini-3.1-flash-lite (tokenizer khác nemotron).
- Latency production (lấy từ vòng 1 + suy diễn theo token).
- Độ chính xác của router 2 tầng (mới có cận trên recall@30).

**Giới hạn:**
- Trả lời được gộp lô theo pack, không phải 1 câu/lời gọi.
- Câu trả lời chưa được judge.
- n nhỏ: chênh 1 câu = 1,5–3 điểm.
- C-BM25 top-1 chỉ là proxy cho trích dẫn của C, không phải pipeline đầy đủ của C (thiếu dense, thiếu LLM).

## Nguồn
- Vòng 1 (D_round1.md) cho LaRA 2502.09977, NoLiMa 2502.05167, Pi-Serini 2605.10848, DCI 2605.05242, GraphRAG/LightRAG/LazyGraphRAG, LLM-JEPA 2509.14252, DSI++ 2212.09744.
- LaRA, long-context vs RAG phụ thuộc độ dài/model: https://arxiv.org/abs/2502.09977
- NoLiMa, suy giảm ở 32k: https://arxiv.org/abs/2502.05167. Trên v2 với văn bản tới ~99k token, tôi không thấy suy giảm ở mức trích Điều (n=33).
- Pi-Serini, BM25 đủ mạnh khi cấu hình tốt: https://arxiv.org/abs/2605.10848. Ủng hộ việc dùng BM25 làm tầng 1 của router.
- OpenRouter prompt caching: https://openrouter.ai/docs/guides/best-practices/prompt-caching
- Cloudflare D1 FTS5: https://developers.cloudflare.com/d1/reference/sql-statements
