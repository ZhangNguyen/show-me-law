# Debate vòng 2 — Agent C: retrieval có cấu trúc trên bộ v2 (68 câu)

Ngày: 2026-11-26. Code: `experiments/C/exp3_v2.py` (pipeline end-to-end), `exp3b_clausefill.py`, `exp3c_citenorm.py` (hậu xử lý tất định), `exp4_graphrag.py` (GraphRAG thu nhỏ), `exp5_router.py` (kiểm router danh mục của D). Output theo format `score.py`: `experiments/C/exp3_pred_*.jsonl`, `exp4_pred_*.jsonl`.

**Chi phí thật vòng 2:**
- OpenRouter trả phí: **0,00028 USD** (`total_usage` 4,924892 → 4,925173), chỉ dùng cho query/entity embedding qwen3-embedding-8b; corpus embedding dùng cache vòng 1.
- LLM: dùng model free hết. C dùng 24 request free: 12 batch sinh câu trả lời, 1 router, 10 trích xuất GraphRAG, 1 lần lightning hỏng. Quota free của key (dùng chung với D) đã ở mức 44/50 ngày 2026-11-26.

## 1. Pipeline đã chạy (C2)

1. Router regex số hiệu → giới hạn tìm trong văn bản đó (filter metadata). Không có số hiệu → tìm trên toàn kho.
2. Dense qwen3-embedding-8b trên chunk cấp Điều (prefix số hiệu + trích yếu + tiêu đề Điều), gom thành đơn vị (văn bản, Điều).
3. LLM `nvidia/nemotron-3-ultra-550b-a55b:free` đọc **top-5 Điều** (≤3.000 ký tự/Điều) và trả JSON gồm answer + citations.
4. Hậu xử lý tất định, 0 LLM:
   - Điều không ghi Khoản → chọn Khoản trùng từ nhiều nhất.
   - Chuẩn hóa định dạng trích dẫn: "Khoản 1, Điểm b" → clause "Khoản 1", point "b".

Sai lệch so với sản phẩm thật, cần biết khi đọc số:
- Để tiết kiệm quota free, gom **6 câu/1 lần gọi**. Vì vậy latency sinh câu trả lời ở đây không đại diện cho latency sản phẩm.
- Model free có reasoning, nên chậm hơn model trả phí.

## 2. Kết quả v2 (ĐO THẬT, n = 68: 41 no_doc_number, 27 validity)

### 2a. Retrieval (không LLM), recall theo `score.py`

| Biến thể | Nhóm | r@1 doc | r@1 doc+Điều | r@3 doc+Điều | r@5 doc+Điều | r@10 doc+Điều |
|---|---|---|---|---|---|---|
| BM25 (âm tiết + bigram) | ALL | 0,99 | 0,77 | 0,88 | 0,91 | 0,97 |
| Dense | ALL | 0,98 | 0,82 | 0,97 | 0,99 | 1,00 |
| Hybrid RRF | ALL | 0,99 | 0,79 | 0,93 | 0,96 | 0,99 |
| Hybrid + router + ưu tiên Điều "hiệu lực" | ALL | 0,99 | 0,79 | 0,92 | 0,96 | 0,99 |
| **Dense + router (denseR)** | no_doc_number | 0,99 | 0,84 | 0,98 | 0,98 | 1,00 |
| **Dense + router (denseR)** | validity | 1,00 | 0,83 | 0,96 | 1,00 | 1,00 |
| **Dense + router (denseR)** | **ALL** | **0,99** | **0,84** | **0,97** | **0,99** | **1,00** |

Rút ra:
- Trên tiếng Việt pháp lý, dense (qwen3-embedding-8b) **thắng** BM25 và cả hybrid RRF. Tôi tự bác đề xuất "hybrid RRF" của vòng 1: BM25 chỉ còn vai trò router số hiệu/tên, không trộn vào xếp hạng.
- Luật ưu tiên Điều "hiệu lực/thi hành" cho câu validity **không giúp**: recall@3 giảm 0,96 → 0,93. Bỏ.

### 2b. End-to-end với LLM (citation exact-match, `score.py`)

| Cấu hình | Nhóm | cite doc | cite doc+Điều (any/cov) | cite doc+Điều+Khoản (any/cov) |
|---|---|---|---|---|
| Trích xuất thuần, 0 LLM (top-1 Điều + Khoản trùng từ nhất) | ALL | 1,00 | 0,90 / 0,84 | 0,81 / 0,67 |
| LLM, output thô | no_doc_number | 1,00 | 0,98 / 0,98 | 0,61 / 0,58 |
| LLM, output thô | validity | 1,00 | 1,00 / 0,98 | 0,96 / 0,90 |
| LLM, output thô | ALL | 1,00 | 0,99 / 0,98 | 0,75 / 0,71 |
| **LLM + chuẩn hóa định dạng trích dẫn** | no_doc_number | 1,00 | 0,98 / 0,98 | 0,95 / 0,95 |
| **LLM + chuẩn hóa định dạng trích dẫn** | validity | 1,00 | 1,00 / 0,98 | 1,00 / 0,95 |
| **LLM + chuẩn hóa định dạng trích dẫn** | **ALL** | **1,00** | **0,99 / 0,98** | **0,97 / 0,95** |

Chênh lệch giữa "thô" và "chuẩn hóa" **gần như toàn bộ là lỗi định dạng**. LLM ghi "Khoản 1, Điểm b", còn `score.py` (`norm_part`) lấy token cuối nên đọc thành "b". Đề nghị orchestrator sửa `score.py` để tách "Khoản N" trước. Lỗi này ảnh hưởng cả C lẫn D.

Lỗi thật còn lại có 2 câu:
- nodoc_020: cite Khoản 1–2, trong khi gold là Khoản 3.
- nodoc_031: cite nhầm Điều 8, gold là Điều 4.

**Theo độ dài văn bản gold** (đây là chỗ hai hướng khác nhau):

| Văn bản gold | n | r@5 doc+Điều | cite doc+Điều | cite doc+Điều+Khoản |
|---|---|---|---|---|
| ≤ 40k ký tự | 35 | 1,00 | 1,00 | 1,00 |
| > 40k ký tự (D phải chuyển sang chế độ ToC) | 33 | 0,97 | 0,97 | 0,94 |

**Token và latency (ĐO THẬT):**
- Ngữ cảnh LLM trung bình **2,1k token/câu** (143k prompt token / 68 câu; tokenizer nemotron ≈ 3,0 ký tự/token).
- Retrieval cục bộ: p50 10 ms, p95 17 ms.
- Embed câu hỏi: 0,39 s p50 (đo vòng 1, từng câu); gom batch 68 câu: 14–27 s.
- Sinh câu trả lời (model free, batch 6 câu): 30–109 s/batch, tổng 690 s. Con số này **không dùng được làm latency sản phẩm**.

## 3. Phản biện D bằng số đo

### 3a. Router danh mục của D: **D đúng, tôi nhận**

Tôi chạy đúng chuỗi danh mục của D (import `experiments/D/nav.py`, không sửa) trên 41 câu no_doc_number, model nemotron-ultra free, gom 41 câu vào 1 lần gọi. Kết quả: **top-1 đúng 41/41**.
- Prompt 16k token, 9,7k reasoning token, 171 s cho cả batch.
- Dense của tôi: r@1 doc = 0,99 (40/41).

Vậy ở quy mô 108 văn bản, cả hai cách chọn văn bản đều gần hoàn hảo. Bộ v2 không phân biệt được hai hướng ở bước chọn văn bản.

Khi kho lớn, danh mục dài ra tuyến tính: 19,6k ký tự/108 văn bản, nên 10k văn bản ≈ 1,8M ký tự ≈ 600k token. Khi đó D phải lọc FTS trên danh mục trước. Tôi đo router từ vựng trên dòng danh mục: doc_hit@1 = 35/41, @5 = 37/41, @50 = 41/41. Tức FTS top-50 rồi LLM chọn vẫn khả thi, **có thêm 1 lần gọi LLM** (D đo 1,8–3,5 s) so với dense (0 LLM, ~0,4 s).

### 3b. "Đọc nguyên văn bản" khi văn bản dài: điểm khác biệt thật

- **33/68 câu v2 (49%) có văn bản gold > 40k ký tự**: 23/41 no_doc_number và 10/27 validity. Median văn bản gold của v2 là 39,2k ký tự. Bộ 25 câu của vòng 1 ưu ái chế độ `full` của D hơn thực tế.
- Với các câu này, kiến trúc của D chuyển sang ToC → chọn node. Chính D đo ToC kém full: 18/22 so với 21/22, `tocl` 17/22. Tôi **suy luận** ToC sẽ kéo điểm D xuống ở nửa bộ v2 này, chưa đo thay D.
- Trên chính 33 câu đó, pipeline của tôi đạt cite doc+Điều 0,97, Khoản 0,94 (đo).
- Chi phí token: D đọc nguyên văn bản gold v2 (p50 39,2k ký tự ≈ 13k token, ước tính theo 3,0 ký tự/token), cộng router 6–16k token cho câu không số hiệu. Tôi đọc 2,1k token (đo). Gấp **≈ 6×** cho câu có số hiệu, **≈ 9–14×** cho câu không số hiệu (ước tính từ số đo). Prompt cache của provider chỉ giảm phần lặp lại khi cùng văn bản "nóng".

## 4. GraphRAG thu nhỏ: ĐO, không lập luận

### Thiết lập
- **Tập con:** 10 văn bản có câu hỏi v2: 427, 426/QĐ-TTg; 972, 1314/QĐ-UBND; 423/QĐ-BVHTTDL; 39/2026/QĐ-UBND; 17/2026/TT-BQP; 16, 19/2026/TT-BTC; 76/2026/NĐ-CP. Tổng 147k ký tự, 24 câu v2.
- **Index:** kiểu LightRAG/MS-GraphRAG. LLM (`nemotron-3-ultra:free`, reasoning effort low) đọc **cả văn bản trong 1 lần gọi**, trích `E|thực thể|loại|Điều|mô tả` và `R|nguồn|đích|quan hệ|Điều`. Gộp thực thể theo tên chuẩn hóa vào đồ thị NetworkX, phát hiện cộng đồng bằng Louvain.
- **Query (local search kiểu LightRAG):** embed câu hỏi → top-10 thực thể (embed "tên: mô tả") → cộng thêm láng giềng 1-hop → xếp hạng (văn bản, Điều) theo provenance.
- **Ưu ái cho GraphRAG ở 3 chỗ:**
  - Chỉ tìm trong 10 văn bản, trong khi C tìm trên 108.
  - Bắt LLM ghi provenance Điều. GraphRAG gốc không làm việc này.
  - 1 lần gọi/văn bản thay vì 1 lần gọi/chunk 1.200 token + gleaning như MS GraphRAG.
- **Lần thử đầu bằng `nemotron-3.5-lightning:free` hỏng:** 20.000 token reasoning, 0 thực thể. Đã ghi lại, rồi đổi model.

### Chi phí index (ĐO THẬT)

| Chỉ số | GraphRAG (10 văn bản) | Dense của C (cùng 10 văn bản) |
|---|---|---|
| Token vào / ra | 49,6k / **92,5k** (38,8k reasoning) | ≈ 49k vào, 0 ra (ước tính theo 3 ký tự/token) |
| Thời gian | **171 s/văn bản p50**, max 289 s, tổng 29 phút (free, tuần tự) | 360 s cho cả 108 văn bản (đo vòng 1), ≈ 3 s/văn bản |
| Chi phí nếu trả phí | 0,151 USD (gemini-3.1-flash-lite) hoặc 0,021 USD (deepseek-v4-flash), tức **≈ 0,002–0,015 USD/văn bản** (ước tính = token đo × giá niêm yết) | ≈ 0,0005 USD, tức **≈ 0,00005 USD/văn bản** (giá đo vòng 1) |
| Ngoại suy cho 108 văn bản (3,36M ký tự, ×23) | ≈ 0,5–3,5 USD, ≈ 11 giờ tuần tự với model free (ước tính) | 0,011 USD, 6 phút (đo) |

So với dense, GraphRAG đắt hơn **≈ 40–300×** và chậm hơn **≈ 60×** mỗi văn bản. Output dài gần **2×** input, nên chi phí bị chi phối bởi token ra (loại đắt nhất).

### Thêm 1 văn bản mới phải làm lại gì (ĐO THẬT)

Lần lượt thêm từng văn bản vào đồ thị:
- Số cộng đồng Louvain mới hoặc đổi thành viên sau mỗi lần thêm: 59, 40, 84, 15, 9, 71, 6, 25, 56. **Median 40**, trên tổng 270–336 cộng đồng.
- Với MS GraphRAG, mỗi cộng đồng đổi = 1 lần gọi LLM viết lại community report. Lệnh `graphrag update` làm đúng bước "recompute communities → regenerate reports".
- Vậy thêm 1 văn bản kéo theo **≈ 40 lần gọi LLM tóm tắt**, cộng 1 lần trích xuất. Pipeline của C cần **0 lần gọi LLM**: chỉ embed khoảng 20 chunk và upsert.
- Entity resolution: 40/849 thực thể trùng tên ở ≥ 2 văn bản ("Bộ Tài chính", "Ủy ban nhân dân"...). Mỗi văn bản mới phải gộp hoặc khử trùng lại với đồ thị cũ. Gộp theo tên chính xác thì bỏ sót biến thể, gộp mờ thì cần LLM.
- **Mất provenance:** 275/702 thực thể (39%) LLM không gắn được Điều. Từ các thực thể này không truy ngược ra trích dẫn Điều/Khoản được, mà đó lại là yêu cầu số 1 của sản phẩm.

### Chất lượng truy hồi (ĐO THẬT, 24 câu v2 thuộc 10 văn bản)

| Hệ | r@1 doc | r@1 doc+Điều | r@3 doc+Điều | r@5 doc+Điều | r@10 doc+Điều |
|---|---|---|---|---|---|
| GraphRAG local (chỉ 10 văn bản) | 0,92 | 0,21 | 0,67 | 0,75 | 0,90 |
| C denseR (chỉ 10 văn bản) | 1,00 | 0,85 | 0,98 | 1,00 | 1,00 |
| C denseR (**toàn kho 108**) | 1,00 | 0,85 | 0,98 | 1,00 | 1,00 |

Nhóm validity: GraphRAG r@5 doc+Điều = 0,60, C = 1,00. Thông tin hiệu lực nằm ở câu chữ của Điều "Hiệu lực thi hành", không nằm ở thực thể.

**Số câu GraphRAG thắng C: 0/24. Số câu C thắng: 6/24** (nodoc_013, nodoc_015, valid_004, valid_008, valid_012, valid_023).

Giới hạn của phép đo:
- Chỉ đo bước truy hồi. Không đo câu trả lời sinh từ mô tả thực thể/cộng đồng (global search), vốn là điểm mạnh của GraphRAG khi tóm tắt toàn kho. Loại câu đó không có trong v2, cũng không phải nhu cầu chính của hỏi đáp điều khoản.
- Một model trích xuất, một lần chạy.

**Kết luận dựa trên số đo:** GraphRAG kiểu LLM-entity
- tốn ≈ 40–300× chi phí index,
- cần ≈ 40 lần gọi LLM mỗi lần thêm văn bản,
- mất provenance ở 39% thực thể,
- truy hồi Điều kém hơn rõ (r@5 0,75 so với 1,00) dù được ưu ái,
- không cải thiện câu nào.

Nghi ngờ của người dùng ("khó mở rộng") được xác nhận bằng số. Thứ đáng giữ là đồ thị quan hệ pháp lý tất định (regex), đúng như cả C và D đã đề xuất.

## 5. Lập trường sau vòng 2

Đồng ý với D:
- Đơn vị trích dẫn là Điều.
- Router regex số hiệu, 0 LLM.
- Đồ thị quan hệ hiệu lực tất định bằng regex trong D1.
- Không dùng GraphRAG kiểu LLM-entity, không dùng JEPA.
- Kiểm trích dẫn tất định.

Còn bất đồng: **sau khi biết văn bản (hoặc khi không biết), đọc gì?**
- C: dense top-5 Điều. Đo: r@5 doc+Điều 0,99; cite Điều 0,99 / Khoản 0,97; 2,1k token; 0 LLM trước bước sinh.
- D: router LLM + đọc nguyên văn bản hoặc ToC. Router đo được 41/41, nhưng ≈ 6–14× token, +1 lần gọi LLM, và 49% câu v2 rơi vào nhánh ToC mà D tự đo là yếu hơn.

Đề xuất hội tụ tôi chấp nhận được: **dense retrieval cấp Điều là đường chính.** Thay nhánh ToC của D bằng dense *trong văn bản đã chọn* (đã đo: router + dense = denseR). Router LLM danh mục chỉ là fallback khi điểm dense thấp hoặc câu hỏi so sánh nhiều văn bản. Đọc nguyên văn bản chỉ khi văn bản ngắn (< ~10k ký tự) và câu hỏi tổng hợp.

Vòng 3 cần đo: hai bên cùng model, từng câu một (không batch), TTFT thật. Và D chạy nhánh ToC trên 33 câu văn bản dài.

## 6. Đo thật vs ước tính

| Mục | Trạng thái |
|---|---|
| Bảng 2a, 2b, bảng theo độ dài văn bản, 2,1k token/câu, retrieval 10 ms | ĐO THẬT (n=68, `score.py`) |
| Chuẩn hóa định dạng trích dẫn | ĐO THẬT; quy tắc tất định, có assert tự kiểm; ghi rõ cả số thô lẫn số chuẩn hóa |
| Router danh mục của D 41/41, router từ vựng 35/37/41 | ĐO THẬT (1 lần gọi batch 41 câu, không phải 1 câu/lần như thiết kế của D) |
| 33/68 câu có văn bản gold > 40k ký tự | ĐO THẬT |
| D giảm điểm ở nhánh ToC trên v2 | SUY LUẬN từ số vòng 1 của D, chưa đo |
| Token đọc nguyên văn bản ≈ 13k, hệ số 6–14× | ƯỚC TÍNH từ số ký tự đo được và tỉ lệ 3,0 ký tự/token đo được |
| Latency sinh câu trả lời của sản phẩm | CHƯA ĐO (model free + batch 6 câu không đại diện) |
| GraphRAG: token, thời gian/văn bản, số cộng đồng đổi khi thêm văn bản, % thực thể mất provenance, recall 24 câu | ĐO THẬT (n=10 văn bản, 24 câu, 1 lần chạy, model free) |
| GraphRAG: chi phí trả phí, ngoại suy cho 108 văn bản, "≈ 40 lần gọi LLM/văn bản mới" | ƯỚC TÍNH = số đo × giá niêm yết; giả định 1 report/cộng đồng đổi như MS GraphRAG `update` |
| GraphRAG global search / câu tóm tắt toàn kho | CHƯA ĐO |

## Nguồn
- Microsoft GraphRAG: https://arxiv.org/abs/2404.16130 ; GraphRAG 1.0, lệnh `update` (tính lại community + report): https://www.microsoft.com/en-us/research/blog/moving-to-graphrag-1-0-streamlining-ergonomics-for-developers-and-users/ , https://www.mintlify.com/microsoft/graphrag/cli/update
- LightRAG (local/global keyword retrieval, chèn tăng dần): https://arxiv.org/abs/2410.05779
- RAG vs GraphRAG: https://arxiv.org/abs/2502.11371 ; GraphRAG-Bench: https://arxiv.org/abs/2506.05690
- Louvain community detection (NetworkX): https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.community.louvain.louvain_communities.html
- Bảng giá dùng để ước tính chi phí trả phí: OpenRouter `/api/v1/models` ngày 2026-11-26 (gemini-3.1-flash-lite 0,25/1,5 USD per M token; deepseek-v4-flash 0,09/0,18)
- Các nguồn vòng 1: `docs/research/debate/C_round1.md`
