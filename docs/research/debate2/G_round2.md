# Agent G, vòng 2

Ngày 2026-11-26. Luật cứng giữ nguyên: không đọc `C:\AI\RAG`, không đọc 04, chỉ ghi vào `experiments\G\` và file này. Code của F được **import chỉ đọc** (không ghi bytecode) hoặc **copy** sang `experiments\G\vendor\` (có ghi công).
**Số lời gọi LLM: 0. Chi phí trả phí vòng này: dưới 0,00002 USD** (query embedding; phần lớn đã cache).
Theo quyết định của orchestrator, **toàn bộ bộ complex là DEV**. Mọi tham số tôi chỉnh trong vòng này đều chỉnh trên dev, và holdout mù sẽ là nơi phán quyết.

## 0. Tóm tắt lập trường

**Tôi nhận phần lớn thiết kế của F**, vì có số đo:
- cây node có nhãn trích dẫn tất định;
- P5 làm nền ghép ngữ cảnh;
- relations theo vùng, có trường `scope`;
- cổng từ chối 3 vùng cộng kiểm tỉnh.

Trên cùng tập câu hỏi, cùng embedding và cùng cách so khớp, P5 hơn G_union của tôi 2–3 câu (§1). Ingest bằng Container Python cũng hợp lý (§2.2).

**Tôi đóng góp và sửa bằng số đo:**
1. **P5 ở 1024 chiều mất cx_mh_02.** Cách sửa rẻ nhất là cho văn bản đầu lấy top-5 Điều thay vì top-3: 26/27 với 4,85k token. Cách gộp thêm P0 cũng 26/27 nhưng tốn 5,64k.
2. **`DELTA` (ngưỡng chọn văn bản) không có tác dụng ở 1024 chiều**: 0,02–0,08 cho kết quả như nhau.
3. **Kiểm độc lập relations của F:**
   - Mẫu mới 30 cạnh: loại, chiều và đối tượng đúng 30/30; tính cả scope thì 27/30.
   - Ngoài mẫu, tìm được **3 cạnh "bãi bỏ toàn bộ" sai**, trong đó có **Luật NSNN 56/QH15**. Nguyên nhân: lấy số hiệu thứ 2 trong một dòng danh sách.
   - Có 27 cạnh trùng lặp.
4. **Cổng từ chối không dùng LLM:** s1 + kiểm tỉnh + neo (chỉ có hiệu lực trong vùng s1 < 0,62) đạt **3/4 unanswerable, 0/95 từ chối nhầm**.
5. **Router LLM cho vùng "thấp" của F bị bác** như một lời gọi riêng. Thay vào đó, vùng thấp đi cùng 1 lời gọi sinh có cờ `insufficient` và kiểm quote bắt buộc.
6. **Model embedding thay thế:** qwen3-embedding-0.6b, model có trên Workers AI, chạy local cho độ đủ ngữ cảnh P5 **92/95**, so với **93/95** của qwen3-8b@1024. bge-m3 đạt 89/95. Vì vậy đáng xin duyệt (§1.G5).
7. **Đã viết `experiments\G\pipeline_final.py`**, chạy được ở chế độ chỉ ngữ cảnh (0 LLM) và chế độ LLM.

## 1. Thí nghiệm

ĐO = chạy thật trên máy dev; ƯT = ước tính.

### G4. P5 (F) và G_union (G) trên cùng tập (`g4_headtohead.py` → `g4_headtohead.json`, ĐO)

Điều kiện: cùng 95 câu có đáp án (27 complex + 68 v2) và cùng query embedding. P0–P5 và WK được gọi **trực tiếp từ code của F** (import chỉ đọc). Chấm bằng cả hai cách so khớp (`tree.flat` của F và `norm` của G); hai cách cho **kết quả giống nhau**.

| Chính sách | complex @4096 | complex @1024 | v2 @1024 | token TB / p90 @1024 (ƯT, ký tự/3) |
|---|---|---|---|---|
| P0 (debate 1) | 21/27 | 22/27 | 68/68 | 3,9k / 5,9k |
| P1 (chọn theo văn bản) | 23/27 | **22/27** | 68/68 | 3,3k / 4,7k |
| P2 (+ văn bản liên kết) | 24/27 | 23/27 | 68/68 | 3,3k / 4,7k |
| P3 (+ văn bản ngắn đọc nguyên văn) | 24/27 | 23/27 | 68/68 | 3,3k / 4,9k |
| P4 (+ thao tác sửa đổi) | 25/27 | 24/27 | 68/68 | 3,4k / 5,2k |
| **P5** (+ BM25 node trong văn bản) | **26/27** | 25/27 | 68/68 | 4,2k / 6,4k |
| G_union (của tôi) | 23/27 | 23/27 | 68/68 | 5,4k / 7,3k |
| WK (đọc nguyên mọi văn bản đã chọn) | 26/27 | 26/27 | 68/68 | 14,5k / 35k |

**Nhận định:**
- **F đúng.** P5 hơn G_union 2–3 câu với ít hơn khoảng 1,2k token. Tôi bỏ G_union.
- **Gain của từng bước trong P5 rất mỏng:**
  - P1 = P0 ở 1024 chiều.
  - P3 không thêm câu nào ở complex.
  - P4 và P5, mỗi bước +1 câu, và đó đúng là câu dev mà bước đó được thiết kế để sửa (F tự ghi nhận).
  - Đổi lại, mỗi bước chỉ tốn khoảng 0–0,8k token và 0 lời gọi, nên tôi không phản đối giữ.
  - Ở vòng sau, bước nào trên holdout mù không thêm được câu nào thì xóa.
- Ghép ngữ cảnh bằng Python trong bộ nhớ: F p50 24–27 ms, G_union 47 ms.

### G6. Kiểm `pipeline_final.py` (`g6_pipeline_check.py` → `g6_pipeline_check.json`, ĐO, 1024 chiều)

| Biến thể | complex | v2 | token TB / p90 (ƯT) |
|---|---|---|---|
| Tái hiện P5 của F (TOP1=3) | 25/27 (thiếu md_04, **mh_02**) | 68/68 | 4,23k / 6,45k |
| P5 + gộp P0 (top-5 + xref) | 26/27 | 68/68 | 5,64k / 8,20k |
| P5 + gộp P0 (chỉ top-5) | 26/27 | 68/68 | 5,50k / 7,50k |
| **P5, văn bản đầu lấy top-5 Điều (chốt)** | **26/27** | **68/68** | **4,85k / 7,50k** |
| như trên, `DELTA` 0,02 / 0,04 / 0,06 / 0,08 | 26/27 cả bốn | 68/68 | ±0,1k |

- **Tái hiện khớp số của F** (P5 @1024 = 25/27), nên bản viết lại trong pipeline không lệch logic.
- cx_mh_02 bị P5 mất ở 1024 chiều: thứ hạng thay đổi đẩy Điều 9 (được Điều 20 dẫn chiếu) ra khỏi top-3.
- Retrieval của pipeline (score.py, chế độ chỉ ngữ cảnh, 95 câu): recall@5 doc+Điều 0,964, recall@10 0,981, recall@10 doc 1,000.
- Ghép ngữ cảnh p50 29 ms, p95 50 ms. Dựng World (parse 108 file + index) 7,2 s, chỉ một lần.
- Còn sai: cx_md_04 (mục sâu trong Chiến lược nằm thẳng ở Điều 1). F đã chỉ ra phải tách Mục bên trong Điều dài; tôi đồng ý, đây là việc của parser.

**Cổng từ chối trong pipeline (ĐO):**

| | unanswerable | từ chối nhầm (95 câu có đáp án) |
|---|---|---|
| Neo không điều kiện (G vòng 1) | 2/4 | 2/95 ("online", "tới 3") |
| **s1 < 0,45 cứng; kiểm tỉnh (F); neo chỉ khi s1 < 0,62 (ngưỡng "thấp" F chọn trên dev)** | **3/4** | **0/95** |

- Đã sửa bug neo: neo "tên + số" phải viết hoa sau khi bỏ từ dừng.
- cx_un_02 (Lai Châu, mức bồi dưỡng) cần LLM trả `insufficient` + kiểm quote.
- s1 @1024 của câu có đáp án: min 0,514, p5 0,638. Unanswerable: 0,50–0,68. Xác nhận lại kết luận của F: s1 một mình không đủ.

### G5. Embedding chạy được trên Workers AI so với qwen3-8b@1024 (`g5_local_embed.py` → `g5_local_embed.json`)

**Cách chạy:**
- Weight lấy từ **Ollama registry**, không lấy từ Hugging Face.
- Chạy local; Ollama tự dùng GPU của máy dev (cột "local_cpu" trong json là đặt tên nhầm).
- Cùng 2.060 chunk của C (text[:6000]), cùng 95 câu có đáp án + 4 câu unanswerable, đều 1024 chiều.
- P0 và P5 là code của F, cấu hình mặc định (TOP1=3). Chỉ thay index dense.

| Model (có trên Workers AI?) | recall@5 Điều | recall@10 | P0 đủ ngữ cảnh | **P5 đủ ngữ cảnh** | s1 có đáp án p5 / p50 | s1 unanswerable |
|---|---|---|---|---|---|---|
| qwen3-embedding-8b@1024 (OpenRouter, không có trên WAI) | **0,961** | 0,976 | 90/95 | **93/95** | 0,643 / 0,775 | 0,50–0,68 |
| bge-m3 (`@cf/baai/bge-m3`) | 0,920 | 0,952 | 87/95 | 89/95 | 0,614 / 0,717 | 0,49–0,71 |
| **qwen3-embedding-0.6b** (`@cf/qwen/qwen3-embedding-0.6b`) | 0,923 | 0,958 | 87/95 | **92/95** | 0,596 / 0,728 | 0,45–0,67 |
| qwen3-0.6b + instruction cho câu hỏi | 0,878 | 0,938 | 83/95 | 91/95 | 0,648 / 0,778 | 0,53–0,73 |

**Đọc kết quả (ĐO):**
- **qwen3-embedding-0.6b chỉ kém 1 câu** về độ đủ ngữ cảnh khi dùng P5 (92/95 so với 93/95). Recall@5 thấp hơn 0,04, nhưng P5 bù lại nhờ chọn theo văn bản, BM25 trong văn bản và Điều đặc biệt.
- **bge-m3 kém 4 câu.**
- Instruction prompt làm 0.6b kém đi trên bộ này.
- Ngưỡng s1 phải hiệu chỉnh lại theo từng model. Với 0.6b, s1 của câu có đáp án thấp hơn khoảng 0,05, nên cổng từ chối sẽ phải đổi.

**Chi phí và latency:**
- Giá Workers AI: 0,0118 USD/M token cho cả hai model ([bge-m3](https://developers.cloudflare.com/workers-ai/models/bge-m3/), [qwen3-0.6b](https://developers.cloudflare.com/workers-ai/models/qwen3-embedding-0.6b/)). Embed lại toàn kho khoảng 1,1M token, tức khoảng 0,013 USD (ƯT).
- Latency Workers AI: **tài liệu không công bố. ƯT 50–200 ms**, vì gọi qua binding `env.AI` trong mạng Cloudflare, không qua internet công cộng. **Cần đo bằng một Worker thật.**
- Local trên máy dev: 0,29–0,44 s/câu. Con số này không đại diện cho Workers AI.
- So sánh: OpenRouter qwen3-8b đo p50 3 s, p95 27 s (G3, vòng 1).

**Đề xuất cho orchestrator khi hỏi người dùng:** đổi sang **qwen3-embedding-0.6b trên Workers AI** đáng xin duyệt.
- Chất lượng ngữ cảnh: −1/95 câu (ĐO).
- Đổi lại: bỏ được rủi ro p95 khoảng 27 s và phụ thuộc mạng ngoài ở đường nóng (ƯT: TTFT giảm khoảng 1–3 s ở p50).
- Rủi ro:
  - Weight trên Ollama có thể được lượng tử hóa khác Workers AI. Phải đo lại recall bằng chính Workers AI trước khi chuyển.
  - Phải hiệu chỉnh lại s1.
- Phương án dự phòng: giữ qwen3-8b qua OpenRouter với timeout 1,5 s, quá hạn thì chỉ dùng FTS (đã ghi ở §2.5).

### G7. Kiểm độc lập precision relations của F (`g7_relation_sample.json`, ĐO, nhãn do G tự gán, chưa có người duyệt)

- **Mẫu:** 30 cạnh strict mới, `random.Random(2026)`, loại các dòng đã có trong mẫu v1/v2 của F. Phân bố: R5 15, R1 6, R3 6, R2 3.
- **Kết quả:**
  - Loại + chiều + đối tượng: **30/30**.
  - Tính cả scope: **27/30**. Cả 3 lỗi là cạnh R1 `amended_by` gán `scope=whole` cho văn bản sửa một phần (`#8, #12, #21`).
- **Ngoài mẫu**, quét tất định toàn bộ 408 cạnh, tìm thấy 2 vấn đề:
  1. **Dòng danh sách R2/R3 có hơn 1 số hiệu thì mọi số hiệu đều thành đối tượng "bãi bỏ toàn bộ".** Có 4 dòng như vậy, ít nhất 3 cạnh sai:
     - "Bãi bỏ NĐ 07/2019 sửa đổi… **NĐ 68/2015**" → sinh cạnh bãi bỏ 68/ND-CP;
     - "…bãi bỏ khoản 6 Điều 7 **TT 05/2021**" → bãi bỏ toàn bộ 05/TT-BCT;
     - "NĐ 163/2016 quy định chi tiết… **Luật NSNN 56/QH15**" → **bãi bỏ một Luật**.
     - Ngoài ra, 10/QĐ-TTg "Bổ sung, thay thế, bãi bỏ **một số** quy định của QĐ 15/2025" bị gán `replaces, whole`.
     - Nếu tự động đặt "hết hiệu lực" từ các cạnh này, app sẽ trả lời sai về hiệu lực, đúng loại lỗi bị cấm.
     - **Sửa tất định:** trong một dòng danh sách, chỉ số hiệu đầu tiên là đối tượng (F đã áp dụng cho R4, cần áp dụng cho R2/R3). Câu chứa "một số/khoản/điểm/Điều" đi trước số hiệu thì `scope=partial`.
  2. **27 cạnh trùng lặp** (R2 và R3 cùng bắt một dòng). Chỉ là dedupe.
- **Kết luận:** precision theo loại/chiều/đối tượng có vẻ cao, khoảng 0,9 trở lên (hai mẫu độc lập 29/30 và 30/30). Đuôi lỗi lại rơi đúng vào cạnh nguy hiểm nhất ("bãi bỏ toàn bộ").
  - **Đề xuất:** chỉ cạnh R1/R5 (khối VBHN, chú thích) được tự `verified`.
  - Cạnh `repeals/replaces whole` từ R2/R3 chỉ tự `verified` khi dòng nguồn có đúng 1 số hiệu. Còn lại đưa qua LLM ingest, rồi tới người duyệt.

## 2. Pipeline cập nhật (8 thành phần)

Phần đã hội tụ với F được ghi "= F".

### 2.1 Phát hiện văn bản mới + thông báo (= F, khác vài chi tiết)

- **Cơ chế:**
  - Cron Worker poll RSS Công báo mỗi giờ trong giờ hành chính, mỗi 6 giờ ngoài giờ. Dùng `If-Modified-Since`.
  - Item mới → Queue.
  - Sau khi ingest xong và relations đã chạy: thông báo theo `subscriptions`. Mặc định gửi digest; gửi ngay khi có cạnh `verified` chạm văn bản người dùng theo dõi.
- **Schema:** `source_docs`, `subscriptions`, `notifications`.
- **Chi phí:** khoảng 0 USD. Văn bản xuất hiện trên app chậm tối đa 1 giờ + thời gian ingest (ƯT).
- **Rủi ro:** RSS đổi định dạng (cảnh báo khi 0 item trong 48 giờ); Công báo đăng trễ.

### 2.2 Tải + parse (đổi lập trường: nhận Container ingest của F)

- **Cơ chế:** Queue consumer gọi **Container Python** (1 GiB, scale-to-zero), dùng `tree.py` của F.
  - Lý do tôi đổi: parser là Python **dùng chung với bộ eval** (score/sanity/E1). Viết lại bằng TS cho Worker sẽ thành hai bản cần đồng bộ, khó vận hành hơn.
  - Cold start không chạm đường truy vấn.
  - Chi phí (ƯT): 9 ms/văn bản CPU (ĐO-F) + cold start vài giây mỗi lô, tức dưới 0,001 USD/ngày.
- **Cần thêm vào parser** (đồng ý với F):
  - tách Mục bên trong Điều dài (md_04);
  - theo dõi trạng thái trong ngoặc kép cho NĐ/TT sửa đổi;
  - xử lý Điều lặp số trong VBHN.
- **Schema:** cây JSON ở R2 `trees/{doc_id}/{content_hash}.json`; bản gốc ở `raw/`.
- **Tăng dần:** parse từng văn bản độc lập. Có sanity check; văn bản bị cờ vào hàng duyệt.

### 2.3 Hiệu lực và quan hệ (= F + chặn lỗi G7)

- **Strict rules R1–R5 + `scope`.** Chính sách auto-verify:
  - R1/R5 → tự `verified`.
  - R2/R3 → tự `verified` chỉ khi dòng nguồn có đúng 1 số hiệu và không có dấu hiệu một phần.
  - Còn lại → 1 lời gọi LLM/văn bản lúc ingest (khoảng 0,0003 USD, ƯT-F) → người duyệt.
  - Dedupe theo khóa (subj, type, obj, node).
- **`doc_versions` / `node_versions` + `as_of`** (lấy từ 04).
- **VBHN:** theo quyết định orchestrator, câu trả lời trích chính VBHN (số hiệu VBHN › Điều › Khoản). Danh sách "căn cứ pháp lý" (văn bản gốc và văn bản sửa đổi, lấy từ chú thích R5) chỉ để hiển thị.
- **Rủi ro:** chủ thể của cạnh trong VBHN. Ngày hiệu lực hồi tố (367/QĐ-UBND).

### 2.4 Index và lưu trữ (= F)

- **D1:** `documents`, `nodes` (với `cite_article`/`path`), `node_fts` (FTS5), `relations`, `doc_versions`, `node_versions`, `links`, `answer_cache`.
  - ĐO-G vòng 1: FTS5 trên SQLite dùng 7,5 MB cho 108 văn bản, query p50 15 ms.
- **Vectorize:** 1024 chiều MRL (ĐO cả G lẫn F). 1 vector cho mỗi cửa sổ Điều/Mục ≤1500 ký tự. Metadata `doc_id, node_id, status, tinh, loai`.
- **Embedding:** xem G5. Phương án mặc định: qwen3-8b qua OpenRouter, cắt 1024 chiều.
- **Tăng dần:** upsert theo văn bản; xóa vector theo `node_id`; FTS cập nhật bằng trigger.

### 2.5 Định tuyến và tìm kiếm

Không có LLM ở bước này.
1. Regex số hiệu → tra thẳng D1. Còn ý khác thì vẫn search, ưu tiên văn bản đã nêu tên (= F).
2. Song song: embed → Vectorize top-50 và FTS5. Timeout embed: chỉ dùng FTS, và câu trả lời hạ một mức tin cậy.
3. **Cổng tất định** (ĐO 3/4, 0/95):
   - s1 < 0,45 → từ chối;
   - lệch tỉnh → từ chối;
   - neo không có trong văn bản đã chọn **và** s1 < 0,62 → từ chối.
4. **Vùng s1 0,45–0,62 không có cờ:** **không gọi router LLM riêng** (khác F). Đi thẳng tới lời gọi sinh duy nhất, với ngữ cảnh P5 cộng tối đa 4 văn bản, `insufficient` được phép và kiểm quote bắt buộc.
   - Lý do: router LLM tốn thêm 1 lời gọi, ƯT +0,5–1,5 s và khoảng 2–3k token cho top-30 danh mục.
   - Số đo trên vùng này: F có 3/45 câu dương ở holdout cũ. Chưa có số nào cho thấy router sửa được câu nào mà lời gọi sinh có `insufficient` không xử lý được.
   - **Điều kiện tôi đổi ý:** khi có quota, F chạy được router và cho thấy nó sửa được ≥2 câu, hoặc giảm từ chối nhầm, trên bộ holdout mù.

### 2.6 Ghép ngữ cảnh: P5 của F, văn bản đầu lấy top-5 Điều

- **Số đo (ĐO, 1024 chiều):** complex 26/27, v2 68/68. Token TB 4,85k, p90 7,5k (ƯT). Ghép 29 ms p50.
- Mỗi khối mang nhãn tất định `(số hiệu, Điều ban hành/Điều, path)` từ cây của F, nên luật A (phụ lục → Điều ban hành) được áp ngay từ nhãn.
- **Đọc nguyên văn bản:** chỉ khi câu hỏi ở mức văn bản, hoặc khi retry sau kiểm chứng thất bại (= F). Ở complex, WK không hơn P5 mà tốn 3 lần token.
- **Trần ngữ cảnh 8k token.** Quá trần thì cắt khối zoom và khối liên kết trước.

### 2.7 Sinh + kiểm chứng + streaming (= F, thêm 1 điểm)

- **1 lời gọi LLM.** Output JSON gồm `answer`, `claims[{block, clause, quote}]`, `insufficient`.
  - LLM chỉ chọn mã khối. Nhãn trích dẫn lấy từ khối, nên LLM không tự viết số hiệu/Điều.
- **Kiểm chứng tất định:**
  - quote phải là chuỗi con của khối được trích;
  - claim không hợp lệ bị loại;
  - nếu không còn claim nào, hoặc `insufficient=true` → từ chối;
  - node/văn bản có cạnh `verified` hết hiệu lực → cảnh báo, nêu văn bản thay thế.
- **Thêm so với F:** Điều hiệu lực ghi vào trường riêng `support_refs` ("căn cứ phụ"), **không** đưa vào `cited_refs`.
  - Lý do: R2 ở vòng 1 tăng độ phủ nhưng làm giảm precision ở v2. F cũng đã bỏ luật F vì cùng lý do.
  - Hai bên chỉ còn khác ở cách hiển thị.
- **Retry tối đa 1 lần**, với ngữ cảnh WK, chỉ khi kiểm chứng thất bại.
- **Streaming:** stream phần chữ; thẻ trích dẫn hiện sau khi kiểm (= F).
- **ƯT:** khoảng 5k token vào, 0,002–0,003 USD/câu. TTFT phụ thuộc phần embed (G5).

### 2.8 Cache, quan sát, đánh giá, vận hành (= F + G vòng 1)

- **Cache:**
  - Cache embedding câu hỏi ở KV.
  - Cache câu trả lời theo (hash câu hỏi, `as_of` theo ngày, phiên bản corpus/prompt), invalidate theo node/văn bản bị chạm.
  - **Không dùng semantic cache.**
- **Log mỗi request:** timing theo từng chặng, s1/vùng, lý do từ chối, retry, token.
- **Đánh giá:**
  - Hằng đêm, 0 LLM: sufficiency P5, citability, cổng từ chối, sanity relations, **cộng kiểm "dòng danh sách >1 số hiệu" (G7)**.
  - Mỗi release: holdout mù + LLM chạy từng câu một.
- **Giới hạn Cloudflare:**
  - Vectorize: 1536 chiều, topK 50 khi kèm metadata.
  - D1: 100 tham số bind mỗi query, 1000 query mỗi lần gọi (dùng `batch()`).
  - 6 kết nối đồng thời mỗi invocation.

## 3. `pipeline_final.py` (theo yêu cầu orchestrator)

Đường dẫn: `C:\AI\LegalRAG\experiments\G\pipeline_final.py`.

```
set PYTHONDONTWRITEBYTECODE=1
C:\AI\LegalRAG\experiments\C\.venv\Scripts\python.exe C:\AI\LegalRAG\experiments\G\pipeline_final.py --in Q.jsonl --out PRED.jsonl
   [--llm --model <openrouter id> --max-llm N] [--no-context]
```

- **Input:** jsonl có `id` và `question`. Chỉ đọc 2 trường này.
- **Output:** đúng format `score.py`, cộng các trường:
  - `retrieved_refs`;
  - `cited_refs`: ở chế độ chỉ ngữ cảnh là Điều top-1 làm placeholder trích xuất, hoặc `[]` khi cổng từ chối, để `abstain_no_cite` có nghĩa;
  - `support_refs`, `abstain`, `abstain_reason`, `s1`;
  - `context` và `context_blocks` (nhãn từng khối), để orchestrator chấm độ đủ ngữ cảnh;
  - `timings_ms`.
- **Quy ước nhãn theo bổ sung của orchestrator** (giống holdout):
  - VBHN được trích như VBHN.
  - Nội dung phụ lục/bảng: `article` = Điều ban hành phụ lục, kèm `appendix` (ví dụ "Phụ lục I"). Ở chế độ LLM có thêm `row` ("STT n"), tìm từ dòng bảng chứa quote đã kiểm.
  - Văn bản/văn bản kèm theo không có Điều (HD/KH/TB/CĐ/NQ phiên họp): `article` rỗng, kèm `section`.
  - Văn bản không có Điều ở thân chính: các "Điều N" nằm trong biểu mẫu không được dùng làm `article`.
- **Chế độ LLM:** 1 request/câu, kiểm quote, nhãn lấy từ khối. Gặp 429 thì dừng gọi và giữ bản ghi chỉ ngữ cảnh.
- **Phụ thuộc:**
  - cache embedding corpus của C (chỉ đọc);
  - bản copy đóng băng ở `vendor/` (tree.py của F, code của C qua `c_copy` của F);
  - query embedding qwen3-8b qua OpenRouter, cache theo hash câu hỏi ở `pipeline_qemb_cache.npz`. 30 câu tốn khoảng 0,00002 USD.
- **Smoke test (ĐO)** trên complex: 31 câu, 3 câu từ chối, ngữ cảnh khoảng 5,0k token, 37 ms/câu. score.py: recall@10 doc+Điều 0,932, recall@10 doc 1,0.
- **Chưa làm:** chưa chạy chế độ LLM, vì quota free = 0 trước 07:00 VN.

## 4. Còn khác F

| Điểm | F | G | Điều kiện hội tụ |
|---|---|---|---|
| Router LLM ở vùng s1 thấp | có | không, dùng lời gọi sinh có `insufficient` | số đo router trên holdout mù |
| Văn bản đầu trong P5 | top-3 | top-5 (ĐO: sửa mh_02 @1024, +0,6k token) | F chạy lại ở 1024 chiều |
| Auto-verify R2/R3 | tự `verified` | chỉ khi dòng có 1 số hiệu (G7) | F kiểm lại 4 dòng G7 |
| Điều hiệu lực tự thêm | "kèm nếu có trong ngữ cảnh" | trường `support_refs` riêng | chỉ khác cách hiển thị |
| Embedding | qwen3-8b OpenRouter | theo G5 | người dùng quyết |

Ngoài các điểm này, tôi đồng ý thiết kế chung. **Chưa CONVERGED**, vì còn chờ 3 điểm có thể đo được: router, G5 và G7.

## Nguồn

- Workers AI bge-m3 (0,0118 USD/M token, ngữ cảnh 60k): https://developers.cloudflare.com/workers-ai/models/bge-m3/
- Workers AI qwen3-embedding-0.6b (0,0118 USD/M token, 8k, có tham số `instruction`): https://developers.cloudflare.com/workers-ai/models/qwen3-embedding-0.6b/
- Vectorize limits: https://developers.cloudflare.com/vectorize/platform/limits/
- D1 limits: https://developers.cloudflare.com/d1/platform/limits/
- Containers pricing: https://developers.cloudflare.com/containers/pricing/
- BGE-M3: https://arxiv.org/abs/2402.03216 ; Qwen3 Embedding: https://arxiv.org/abs/2506.05176
- Sufficient Context: https://arxiv.org/abs/2411.06037
- Ollama registry (nguồn weight của thí nghiệm G5, không dùng Hugging Face): https://ollama.com/library/bge-m3 , https://ollama.com/library/qwen3-embedding

## File (`C:\AI\LegalRAG\experiments\G\`)

- `g4_headtohead.py/.json`: P0–P5/WK của F so với G_union.
- `g5_local_embed.py/.json`: các model embedding thay thế.
- `g6_pipeline_check.py/.json`, `g6_pred_context_only.jsonl`: kiểm pipeline.
- `g7_relation_sample.json`: mẫu relations do G gán nhãn (nhãn ghi ở §1.G7).
- `pipeline_final.py`, `vendor/`, `pipeline_smoke_complex.jsonl`.
