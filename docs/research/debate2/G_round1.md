# Agent G, vòng 1: pipeline "tất định trước, 1 lời gọi LLM mỗi câu"

Ngày 2026-11-26. Vai trò: ưu tiên đơn giản, độ trễ thấp, chi phí thấp, vận hành và build lại tăng dần dễ trên Cloudflare. Trích dẫn đúng và đúng hiệu lực là ràng buộc cứng, không đánh đổi.
Code và số đo thô ở `C:\AI\LegalRAG\experiments\G\`. Không đọc `C:\AI\RAG` và `04_method_debate.md`. Không sửa file của ai khác. Script chạy bằng python của `experiments\C\.venv` (chỉ đọc, `PYTHONDONTWRITEBYTECODE=1`). Embedding corpus tái dùng `experiments\C\emb_qwen3_8b.npy`, chỉ đọc.
**Chi phí vòng này: khoảng 0,00008 USD**, toàn bộ là query embedding. **0 lời gọi LLM.**

## 0. Nguyên tắc thiết kế

1. **Đường nóng tối đa 1 lời gọi LLM** (sinh câu trả lời). Mọi bước định tuyến, ghép ngữ cảnh, kiểm trích dẫn và cảnh báo hiệu lực đều là quy tắc tất định trên D1/Vectorize.
   - LLM thứ 2 chỉ chạy khi kiểm chứng tất định thất bại (retry có điều kiện).
2. **LLM ở ingest được phép**, vì chạy ngoài đường nóng, theo từng văn bản và có thể cache. Ví dụ: xác nhận quan hệ hiệu lực.
3. **Không có bước rebuild toàn cục.** Mỗi văn bản là một đơn vị upsert độc lập ở R2, D1 và Vectorize.
4. **Không dùng Container cho đường chính.** docx/HTML parse được trong Worker. Container chỉ dùng cho PDF scan/OCR, scale-to-zero.
5. Cơ chế nào thêm latency hoặc lời gọi thì phải chỉ ra được số câu nó sửa. Nếu chưa đo được thì để sau cờ (flag), mặc định tắt.

## 1. Thí nghiệm vòng này

Tất cả không gọi LLM. ĐO = chạy thật, ƯT = ước tính.

**Chia dev/holdout bộ câu khó** (`common.split_complex`, cố định trước khi chạy): trong mỗi category, sắp id rồi lấy vị trí chẵn làm dev, lẻ làm holdout.
- Dev 16 câu (15 có đáp án). Holdout 15 câu (12 có đáp án).
- Tham số (`delta`, `T`, ngưỡng) chỉ chọn trên dev.
- **Thú nhận:** tôi đã in danh sách ref gold của cả 31 câu khi đọc dữ liệu. Các biến thể G1b–G1d và phần v2 của cổng từ chối G2b được viết **sau khi xem kết quả holdout của G1**. Vì vậy chúng được đánh dấu "exploratory/post-hoc", và holdout không còn sạch cho chúng.
- v2 (68 câu) dùng làm kiểm tra hồi quy.

### G1. Mức đủ ngữ cảnh và cắt chiều embedding (`g1_context.py`, ĐO)

Chỉ số chính "all_segs" là số câu mà ngữ cảnh chứa **mọi** đoạn trích gold. Token ước tính bằng ký tự/3 (ƯT).

**(a) Cắt chiều embedding theo MRL.** Vectorize giới hạn tối đa 1536 chiều ([limits](https://developers.cloudflare.com/vectorize/platform/limits/)), trong khi qwen3-embedding-8b trả về 4096 chiều. Vì vậy đường dense của debate 1 **không deploy nguyên trạng được**.

| dims | recall@5 Điều v2 | recall@5 Điều cx-holdout | C_base all_segs v2 / dev / holdout |
|---|---|---|---|
| 4096 | 0,897 | 0,715 | 68/68, 12/15, 9/12 |
| 1536 | 0,912 | 0,694 | 68/68, 12/15, 9/12 |
| **1024** | **0,912** | **0,715** | **68/68, 13/15, 9/12** |
| 512 | 0,912 | 0,715 | 68/68, 13/15, 9/12 |

- **Kết luận: dùng 1024 chiều**, không mất chất lượng.
- Qwen3-Embedding hỗ trợ MRL ([arXiv 2506.05176](https://arxiv.org/abs/2506.05176)).
- Lưu trữ giảm 4 lần. 2.060 vector × 1024 chiều = 2,1M chiều, nằm trong mức miễn phí 10M chiều lưu trữ ([pricing](https://developers.cloudflare.com/vectorize/platform/pricing/)).

**(b) Các chính sách ghép ngữ cảnh** (4096 chiều, bảng đầy đủ trong `g1_context.json`)

| Chính sách | v2 all_segs | dev all_segs / seg_cov | holdout all_segs / seg_cov | token p50 / p90 (ƯT) |
|---|---|---|---|---|
| C_base (đã hội tụ ở debate 1) | 68/68 | 12/15, 0,914 | 9/12, 0,917 | 3,4k / 6,3k |
| G_docdiv (đăng ký trước) | 66/68 | 13/15, 0,922 | **8/12**, 0,903 | 2,3k / 4,0k |
| G_docdiv không zoom | 64/68 | 13/15 | 7/12 | 1,9k / 3,5k |
| whole_top1 (kiểu D) | 67/68 | 12/15 | 9/12 | 12k / 52k |
| **whole_top2** | **68/68** | **15/15** | **12/12** | **24–27k / 50–77k** |

- **Kết quả G_docdiv là âm và tôi báo đúng như vậy.** Chia chỗ theo văn bản giúp multi_doc (0,73 → 0,83 seg_cov) nhưng làm mất multi_hop và bảng. Nguyên nhân: mỗi văn bản chỉ có 3 Điều và cap 4k ký tự. Trên holdout nó kém C_base.
- **In-doc lexical zoom** (BM25 trên cửa sổ 4 dòng bên trong văn bản đã chọn) là phần có ích. Bỏ zoom thì holdout giảm 8 → 7 và v2 giảm 66 → 64. Zoom vươn tới bảng, phụ lục và mục sâu mà không cần embed thêm.

**(c) G_union** (exploratory, `g1b_union.py`) = C_base + phần thêm của G_docdiv: header + Điều hiệu lực của mọi văn bản trong ngưỡng `delta`, văn bản liên kết 1 bước, và zoom. Ở 1024 chiều:

| | v2 | dev | holdout | token p50 / p90 (ƯT) |
|---|---|---|---|---|
| C_base | 68/68 | 13/15 (0,937) | 9/12 (0,917); gold-Điều-trong-ctx 0,78 | 3,3k / 5,8k |
| G_union | 68/68 | 14/15 (0,967) | 9/12 (0,931); gold-Điều-trong-ctx **0,856** | 4,4k / 7,4k |

- G_union không làm hỏng câu nào và tăng số Điều gold có mặt trong ngữ cảnh, điều kiện cần để trích dẫn được. Chi phí là khoảng +1,1k token.
- 3 câu holdout còn hỏng đều là multi_doc (md_04, md_06, vr_02). Ở cả 3, văn bản gold nằm trong top-2 nhưng thiếu đúng Điều cần.

**(d) Escalation có điều kiện** (exploratory, `g1d_escalate.py`). Kích hoạt khi văn bản thứ 2 có điểm dense trong khoảng 0,03 so với văn bản đầu; khi đó nạp nguyên top-2 văn bản, cap 30k ký tự.
- Dev: 15/15.
- Holdout: vẫn 9/12, vì cả 3 câu hỏng không kích hoạt.
- Tỉ lệ kích hoạt: v2 3%, bộ câu khó 15%.
- **Trigger theo khoảng cách điểm dense không tổng quát hóa.** Ghi nhận thẳng.
- `g1c_shortdoc.py` ("nạp cả văn bản ngắn") không giúp gì.

**Đọc kết quả.**
- Mức đủ ngữ cảnh tuyệt đối chỉ đạt được khi đọc nguyên 2 văn bản, tức khoảng 6–7 lần token.
- Mức đủ ngữ cảnh chưa phải là trả lời đúng. Ngữ cảnh dài làm giảm khả năng dùng thông tin ([NoLiMa arXiv 2502.05167](https://arxiv.org/abs/2502.05167)). Cần đo end-to-end (vòng 2) trước khi trả 6–7 lần token cho mọi câu.

### G2. Hậu xử lý trích dẫn tất định trên output LLM có sẵn (`g2_postproc.py`, ĐO, 0 LLM)

Áp dụng lên output LLM của debate 1 (C và D, chỉ đọc). Hai quy tắc được viết từ nhược điểm 2 và 3 trong brief:
- **R1:** trích dẫn Phụ lục/STT → thêm Điều ban hành phụ lục, giữ nguyên đường dẫn phụ lục để hiển thị.
- **R2:** câu hỏi về thời điểm/hiệu lực (regex) → thêm Điều hiệu lực, và Khoản chứa "hiệu lực", của mọi văn bản đã trích.

| Tập | raw: Điều any / cov / Khoản cov | R1+R2 | precision proxy (Điều trích đúng gold) |
|---|---|---|---|
| cx-**holdout**, output C | 0,75 / 0,59 / 0,51 | **0,83 / 0,83 / 0,72** | 0,76 → 0,77 |
| cx-**holdout**, output D | 0,67 / 0,57 / 0,43 | **0,83 / 0,81 / 0,64** | 0,61 → 0,64 |
| cx-dev, output C | 0,80 / 0,67 / 0,59 | 0,93 / 0,87 / 0,81 | 0,77 → 0,80 |
| v2, output C | 0,985 / 0,978 / 0,951 | 0,985 / 0,985 / 0,958 | **0,915 → 0,821** |
| v2, output D | 0,985 / 0,971 / 0,907 | 0,985 / 0,985 / 0,922 | **0,968 → 0,842** |

- Trên holdout, độ phủ Điều tăng khoảng **+0,24** ở cả hai hệ, với 0 ms và 0 USD.
- Cái giá là precision trên v2 giảm khoảng 0,1–0,13, vì có trích thừa Điều hiệu lực hoặc Điều ban hành.
- Đề xuất: hiển thị các trích dẫn này thành nhóm riêng **"căn cứ phụ"** (Điều hiệu lực, Điều ban hành phụ lục), tách khỏi trích dẫn chính. Như vậy không làm loãng trích dẫn chính mà vẫn đủ căn cứ. Đây là cách sửa nhược điểm 2 và 3 không cần prompt dài hay lời gọi thêm.

**G2b. Tín hiệu từ chối tất định.** Kiểm tra neo trong câu hỏi: tên riêng, cụm tên + số, từ ASCII không có trong từ vựng kho. Neo phải xuất hiện trong top-2 văn bản.

| | unanswerable bị gắn cờ | câu có đáp án bị gắn cờ nhầm (v2 + cx) |
|---|---|---|
| v1 (đăng ký trước, sau 3 lần sửa bug regex) | 2/4 ("Quân y 103", "flycam") | 2/95 |
| v2 + kiểm thẩm quyền địa phương (**post-hoc**) | 3/4 (thêm "Hà Nội" không phải cơ quan ban hành) | 2/95 |

- Điểm cosine top-1 **không** dùng làm ngưỡng được: unanswerable nằm trong 0,50–0,68, còn p5 của câu có đáp án là 0,64.
- n=4 nên số liệu chỉ mang tính chỉ báo. Dùng làm **cờ** đưa vào prompt và bước kiểm chứng, không từ chối một mình.
- cx_un_02 (Lai Châu, mức bồi dưỡng) cần LLM kết hợp kiểm quote mới bắt được.

### G3. Latency phần tất định (`g3_latency.py`, ĐO trên máy dev)

- **SQLite FTS5** (cùng engine với D1), 2.060 node:
  - build 0,54 s;
  - insert tăng dần mỗi văn bản p50 4,3 ms, max 18 ms;
  - DB 7,5 MB;
  - query p50 15 ms, p95 26 ms (chưa tính round-trip Worker→D1).
- **Recall@5 Điều** (n=88 câu có đáp án):
  - FTS5: 0,814;
  - dense-1024: **0,961**;
  - gộp ngây thơ 3+2: 0,944.
  - **Không bỏ được dense.** FTS5 chỉ là dự phòng khi timeout, và là nguồn cho zoom trong văn bản.
- **Query embedding qwen3-8b qua OpenRouter, mỗi request 1 câu** (đúng như production), n=12:
  - p50 **2,98 s**, p95 **26,7 s** (1 outlier 29 s);
  - debate 1 đo p50 3,35 s.
  - Đây là nút cổ chai số 1 về latency, lớn hơn cả LLM TTFT.
- Ghép ngữ cảnh G_union bằng Python (gồm BM25 zoom trên khoảng 30k cửa sổ): p50 40–60 ms. Ở production, bước này thành 1 truy vấn FTS5 lọc `doc IN (…)`.

## 2. Pipeline đề xuất (8 thành phần)

### 2.1 Phát hiện văn bản mới + thông báo

- **Cơ chế:**
  - Cron Worker poll RSS Công báo (`cac-van-ban-moi-ban-hanh.rss`) mỗi 1 giờ trong giờ hành chính, 1 lần/đêm ngoài giờ. Dùng `If-None-Match`.
  - Item mới (khóa = số hiệu chuẩn hóa + id nguồn) → 1 message Queue.
  - Sau khi ingest xong: khớp `subscriptions` bằng metadata tất định (loại, cơ quan, tỉnh, từ khóa trích yếu). Không dùng LLM phân loại lĩnh vực ở v1.
  - Kênh: in-app (bảng `notifications`) và email digest hằng ngày.
- **Schema:**
  - `source_items(source, source_id, so_hieu_norm, url, title, first_seen, content_hash, status)`
  - `subscriptions(user_id, filters_json, channel)`
  - `notifications(user_id, doc_id, created_at, read_at)`
- **Latency/chi phí (ƯT):** Cron CPU dưới 10 ms/lần. Khoảng 720 request/tháng tới nguồn, gần như 0 USD.
- **Tăng dần:** bản chất đã tăng dần. Đính chính được phát hiện qua `content_hash` và tạo version mới.
- **Rủi ro:** RSS đổi format → cảnh báo khi 0 item 24 giờ liên tiếp, lưu HTML thô ở R2. Công báo trễ vài ngày so với ngày ký → hiển thị "cập nhật tới ngày X".

### 2.2 Tải về + parse

- **Cơ chế:**
  - Queue consumer **Worker** (không phải Container) tải HTML/docx. docx = zip + XML (JS: `fflate` + parser XML). Debate 1 đo parse 108 file trong 2,9 s Python, khoảng 27 ms/file. Vừa trong giới hạn CPU Worker paid (mặc định 30 s, tối đa 5 phút; [limits](https://developers.cloudflare.com/workers/platform/limits/)).
  - PDF scan → Container `standard-1`, scale-to-zero ([pricing](https://developers.cloudflare.com/containers/pricing/)). Chỉ dùng khi cần OCR, nên cold start không chạm đường nóng.
- **Cây:** Văn bản › [văn bản con: Quy chế/Quy định kèm QĐ] › [Phần/Chương/Mục] › Điều › Khoản › Điểm.
  - Phụ lục là node riêng, gồm: `appendix` › `section` (Phần I/II, I.A…) › `row`.
  - Mỗi dòng bảng giữ dòng tiêu đề cột và khử lặp ô gộp.
  - Chú thích VBHN `[n]` → bảng `footnotes` gắn vào node chứa marker.
  - Theo dõi trạng thái "trong ngoặc kép" để Khoản/Điểm trích dẫn trong văn bản sửa đổi không bị nhận nhầm (01 §B3.7).
  - Chuẩn hóa NFC/NFKC + map Cyrillic (4/108 file bị ảnh hưởng).
- **Schema:** `nodes(id, doc_id, parent_id, kind[doc|subdoc|part|chapter|section|article|clause|point|appendix|appx_section|row|footnote|para], label, path_label, ord, text, char_start, char_end, text_hash)`.
  - `path_label` là chuỗi hiển thị/trích dẫn, ví dụ `563/QĐ-BYT › Phụ lục I › STT 4`, và luôn có `issuing_article_id`.
  - Đây chính là R1 ở G2, được làm từ lúc ingest, không làm ở bước sinh.
- **Tăng dần:** parse một văn bản → JSON ở R2 (`parsed/{doc_id}/{content_hash}.json`) → upsert D1 theo `doc_id`. Re-parse toàn kho chỉ khi đổi parser; chạy theo lô qua Queue, không chặn hệ thống.
- **Rủi ro:** parser regex sai ở văn bản lạ.
  - Gate chất lượng: số Điều liên tục, không có Điều rỗng ngoài các Điều "(được bãi bỏ)". Fail → hàng chờ người duyệt, văn bản vẫn tìm được ở mức đoạn.
  - Bảng ô gộp phức tạp: cần golden test.

### 2.3 Hiệu lực và quan hệ

- **Cơ chế (tất định trước):**
  - Regex chỉ chạy ở các **vùng cấu trúc**:
    - (i) Điều "Hiệu lực thi hành" / "Điều khoản chuyển tiếp";
    - (ii) Điều 1 của văn bản bãi bỏ (danh sách);
    - (iii) khối "được sửa đổi, bổ sung bởi:" ở đầu VBHN;
    - (iv) chú thích `[n]` của VBHN;
    - (v) tiêu đề Điều của văn bản sửa đổi ("Sửa đổi, bổ sung điểm i khoản 2 Điều 2").
  - Loại các câu "cụm từ … được thay thế", là nguồn sai chính trong precision 55% của debate 1.
  - **LLM chỉ ở ingest**, 1 lời gọi/văn bản, gom mọi ứng viên của văn bản đó, để xác nhận chiều và loại quan hệ (ƯT khoảng 3k token, khoảng 0,0005 USD/văn bản).
  - Đối chiếu tình trạng hiệu lực của vbpl.vn khi có API.
  - Trạng thái cạnh: `candidate` → `verified` (LLM + regex đồng thuận, hoặc người duyệt) / `rejected`.
- **Schema:**
  - `relations(src_doc, src_node, type[amends|replaces|repeals|repeals_part|consolidates|continues|effective], target_so_hieu, target_doc?, target_node?, effective_date, status, evidence_text, evidence_node)`
  - `doc_versions(doc_id, node_id?, valid_from, valid_to, superseded_by, basis_relation_id)`
  - `as_of` mặc định là hôm nay.
  - VBHN chỉ dùng để hiển thị. Trích dẫn trỏ về văn bản gốc và văn bản sửa đổi, qua footnote → relation.
- **Hiển thị:** chỉ cạnh `verified` mới được nói như sự thật ("đã bị bãi bỏ bởi…"). Cạnh `candidate` → "có thể đã được sửa đổi, xem [dòng nguồn]".
- **Tăng dần:** văn bản mới chỉ thêm cạnh của chính nó. Sau đó cập nhật `doc_versions` của các target có trong kho, và invalidate cache của các target đó (§2.8).
- **Rủi ro:** precision. **Chưa đo ở vòng này.** Vòng 2 sẽ dán nhãn tay khoảng 40 dòng để đo precision của regex chỉ-vùng-cấu-trúc.
  - Nếu ≥90% thì LLM ingest chỉ cần cho phần còn lại.
  - Target không có trong kho (cx_vr_*) vẫn lưu cạnh theo số hiệu, để trả lời "A đã bãi bỏ B".

### 2.4 Index và lưu trữ

- **R2:** bản gốc (docx/HTML/PDF), JSON đã parse, file eval.
- **D1** (1 DB, đo tỷ lệ 7,5 MB/108 văn bản; ƯT tối đa khoảng 140k văn bản trong giới hạn 10 GB, [limits](https://developers.cloudflare.com/d1/platform/limits/)). Gồm:
  - `documents`, `nodes`, `relations`, `doc_versions`, `footnotes`;
  - `links(src_doc, dst_doc)`: số hiệu được nhắc đến, dùng cho văn bản liên kết 1 bước;
  - FTS5 `nodes_fts` trên Điều, Khoản, dòng bảng, đoạn TB/CĐ/KH.
  - Lưu ý về FTS5 trên D1: tài liệu giá không nói rõ cách tính rows read; cần đo trên D1 thật.
- **Vectorize**, 1 index 1024 chiều (qwen3-embedding-8b cắt MRL, **ĐO không mất recall**):
  - 1 vector/Điều (hoặc cửa sổ Khoản nếu Điều dài), prefix "số hiệu + loại + trích yếu + tiêu đề Điều";
  - metadata: `doc_id, doc_type, province, status`.
  - **Dòng bảng và đoạn zoom KHÔNG embed**, chỉ FTS. Chi phí embed không tăng theo số dòng bảng.
- **Embedding corpus:** OpenRouter, batch ở ingest (debate 1 đo toàn kho 0,011 USD).
- **Tăng dần:** thêm/sửa 1 văn bản gồm:
  - xóa vector theo prefix id `doc_id:*` (id lưu trong D1);
  - upsert ≤1000 vector/batch;
  - insert node + FTS (ĐO 4–18 ms/văn bản ở SQLite).
  - Không rebuild.
- **Rủi ro:**
  - Vectorize nhất quán sau vài giây khi upsert, chấp nhận được.
  - Đổi model embedding = re-embed toàn kho (khoảng 0,01 USD hiện tại), chạy qua Queue.

### 2.5 Định tuyến và tìm kiếm

Không có LLM ở bước này.
1. Regex số hiệu và "Điều N (khoản M) của …" → tra thẳng D1. Không search, không embed.
2. Còn lại: **song song** (a) embed câu hỏi → Vectorize top-50 và (b) FTS5 top-40. Timeout embed: dùng FTS-only và đặt cờ `low_conf`.
3. **Nhiều văn bản:** chọn các văn bản có điểm trong khoảng `delta`=0,02 của văn bản đầu, tối đa 3 (chọn trên dev). Thêm văn bản liên kết 1 bước từ bảng `links`. Không tách câu hỏi con bằng LLM, vì chưa có số đo nó sửa được câu nào mà G_union không sửa.
4. **Mơ hồ** (cờ neo G2b, hoặc top văn bản thuộc tỉnh khác tỉnh trong câu): không gọi LLM router. Trả câu hỏi làm rõ theo template, kèm 3 văn bản ứng viên dạng chip để người dùng chọn.
5. **Latency:**
   - D1 FTS 15–26 ms + round-trip (ƯT 10–30 ms).
   - Vectorize (ƯT 30–80 ms, docs không công bố).
   - **Embedding là phần quyết định:** OpenRouter đo p50 3 s / p95 27 s, không chấp nhận được cho p95.
   - Đề xuất kiểm ở vòng 2: Workers AI có `bge-m3` và `qwen3-embedding-0.6b` chạy ngay trong mạng Cloudflare ([models](https://developers.cloudflare.com/workers-ai/models/)). bge-m3 có cả trên OpenRouter, nên có thể embed corpus và query cùng một model.
   - Cần: đo recall bge-m3 so với qwen3-8b trên v2 và bộ câu khó. Việc này cần embed lại corpus khoảng 0,01 USD, vượt quy tắc "chỉ query embedding", nên xin orchestrator duyệt.
   - Ràng buộc "embedding qua OpenRouter" có thể phải nới. Đây là quyết định của người dùng.

### 2.6 Ghép ngữ cảnh

- **Mặc định: G_union** (ĐO: v2 68/68, dev 14/15, holdout 9/12, gold-Điều-trong-ctx 0,856; khoảng 4,4k token p50, 7,4k p90; ƯT). Gồm:
  - top-5 Điều;
  - ≤3 Điều được dẫn chiếu trong cùng văn bản;
  - chú thích VBHN;
  - header + Điều hiệu lực của mọi văn bản trong `delta`;
  - 1 văn bản liên kết (header + Điều tốt nhất);
  - 2 cửa sổ zoom FTS bên trong mỗi văn bản đã chọn (vươn tới bảng, phụ lục, mục sâu);
  - cảnh báo hiệu lực từ `relations` (chỉ cạnh `verified` được phát biểu như sự thật).
- **Trần cứng 8k token** để giữ TTFT.
- **Escalation lên nguyên văn bản** (top-2, cap 30k ký tự mỗi văn bản), chỉ khi:
  - (a) kiểm chứng sau sinh thất bại (§2.7);
  - (b) câu hỏi ở mức văn bản ("quy định những gì", "gồm những văn bản nào");
  - (c) văn bản gold ngắn.
- Trigger theo khoảng cách điểm dense **đã đo và không tổng quát hóa** (holdout 0/3), nên không dùng.
- Không đọc nguyên văn bản mặc định. ĐO được whole_top2 đủ ngữ cảnh 100%, nhưng tốn 24–27k token p50 và tới 77k p90 (ƯT), khoảng 5,5 lần G_union, và chưa có bằng chứng end-to-end rằng nó trả lời đúng hơn.

### 2.7 Sinh câu trả lời + kiểm chứng + streaming

- **1 lời gọi LLM.** Model rẻ và nhanh, ví dụ gemini-3.1-flash-lite; chọn bằng eval vòng 2.
- **Output:** đoạn trả lời trước, sau đó là khối citation dạng JSON lines `{node_id hoặc (số hiệu, Điều, Khoản), quote}`.
  - Prompt yêu cầu dùng nhãn node có sẵn trong ngữ cảnh. Mỗi block ngữ cảnh mang `node_id`.
- **Streaming:** stream đoạn trả lời ngay. Panel trích dẫn hiện sau khi kiểm chứng xong (ƯT dưới 50 ms).
- **Kiểm chứng tất định:**
  1. quote phải là chuỗi con (đã chuẩn hóa) của node được trích;
  2. chuẩn hóa citation về `node_id`;
  3. **R1/R2** (ĐO: +0,24 độ phủ Điều trên holdout), hiển thị thành nhóm "căn cứ phụ";
  4. node trích có `valid_to < as_of` hoặc có cạnh `verified` sửa đổi/bãi bỏ → gắn cảnh báo và liên kết văn bản mới;
  5. cờ neo/thẩm quyền (G2b) + "không có quote hợp lệ nào" → thay câu trả lời bằng từ chối chuẩn.
- **Retry tối đa 1 lần**, không stream, với ngữ cảnh escalation, chỉ khi bước 1 hoặc 2 thất bại.
- **Chi phí (ƯT):** khoảng 5k token vào, 400 ra, cỡ 0,002 USD/câu với flash-lite. Debate 1 ước tính 0,0016 USD cho 2,1k token. Đọc nguyên văn bản khoảng 0,007 USD.
- **TTFT mục tiêu (ƯT):** khoảng 1,2–2,5 s nếu embed ở edge; khoảng 3,5–5 s nếu giữ OpenRouter p50 (p95 có thể trên 25 s).

### 2.8 Cache, quan sát, đánh giá, vận hành

- **Cache câu trả lời:**
  - Khóa = hash(câu hỏi đã chuẩn hóa, `as_of` theo ngày, phiên bản parser/prompt); lưu ở D1 hoặc KV.
  - Lưu kèm danh sách `doc_id` đã dùng.
  - Invalidate khi có cạnh/phiên bản mới chạm tới các `doc_id` đó (lấy từ 04).
  - **Không dùng semantic cache.** Trong pháp lý, hai câu gần giống nhau có thể khác tỉnh hoặc khác đối tượng; đó chính là kiểu câu unanswerable.
  - Cache query-embedding theo hash câu hỏi: rẻ, cắt 3 s cho câu lặp.
- **Quan sát:**
  - Mỗi request ghi timing theo stage (embed, vectorize, fts, assemble, ttft, verify), cờ (`low_conf`, `escalated`, `retry`, `refused`), token, cost.
  - Ghi vào Workers Analytics Engine / Logs.
  - Cảnh báo khi p95 embed vượt 2 s hoặc tỉ lệ retry vượt 10%.
- **Đánh giá liên tục:**
  - Chạy ở CI (không chạy trên Cloudflare): `score.py` trên v2 + dev mỗi lần đổi parser/prompt.
  - **Holdout chỉ chạy ở mốc phát hành.**
  - Thêm chỉ số: độ đủ ngữ cảnh (0 LLM), từ chối đúng/nhầm, precision trích dẫn, latency từng câu (không gộp lô).
  - Judge LLM chỉ chấm mẫu (ví dụ 20 câu/tuần), vì quota.
  - Bổ sung câu unanswerable: hiện chỉ có 4, quá ít để chỉnh ngưỡng.
- **Vận hành (ƯT, chi phí hạ tầng ở 10k câu/tháng):**
  - Workers paid 5 USD/tháng.
  - D1 và Vectorize nằm trong mức included: 10k × 1024 = 10M chiều truy vấn, dưới 50M.
  - LLM khoảng 20 USD; embedding không đáng kể.
  - Giới hạn cần canh:
    - subrequest/request: 10.000 trên gói paid, thừa;
    - 6 kết nối đồng thời mỗi invocation, nên cần gộp truy vấn D1 bằng `batch()`;
    - D1 tối đa 100 tham số bind mỗi query, ảnh hưởng `IN (...)` node id;
    - Vectorize topK tối đa 50 nếu trả kèm metadata.

## 3. Lập trường với F (dự đoán) và câu hỏi gửi F

Tôi chấp nhận, vì có số đo hoặc chi phí ngoài đường nóng:
- G_union thay cho C_base (+1,1k token);
- R1/R2;
- in-doc zoom;
- LLM xác nhận quan hệ lúc ingest.

Tôi phản đối ở mặc định cho đến khi có số đo end-to-end:
- (a) **LLM tách câu hỏi con / router LLM trên đường nóng:** +1 lời gọi, ƯT +0,5–1,5 s. G_union đã đạt dev 14/15 mà không cần.
- (b) **Đọc nguyên văn bản cho mọi câu:** 5,5 lần token.
- (c) **Reranker API:** debate 1 đo +2,15 s.

Câu hỏi cho F:
1. Với 3 câu holdout còn hỏng (md_04, md_06, vr_02), cơ chế của F sửa được bao nhiêu câu, tốn bao nhiêu ms và USD?
2. F có chấp nhận escalation "chỉ khi kiểm chứng thất bại" thay cho "luôn đọc nguyên văn bản" không?
3. F đề xuất trigger tất định nào tổng quát hơn khoảng cách điểm dense?

## 4. Việc cho vòng 2

1. Khi quota reset: chạy end-to-end (≤3 request, từng câu một) G_union so với whole_top2 trên holdout, đo TTFT thật.
2. Dán nhãn tay khoảng 40 dòng `relations`, đo precision của regex chỉ-vùng-cấu-trúc.
3. Xin duyệt khoảng 0,01 USD để embed corpus bằng bge-m3, đo recall so với qwen3-8b. Nếu ngang nhau thì chuyển query embedding sang Workers AI.
4. Parser bảng thành node `row`, đo zoom theo dòng bảng thay cho cửa sổ 4 dòng.

## Nguồn

- Cloudflare Vectorize limits: https://developers.cloudflare.com/vectorize/platform/limits/ ; pricing: https://developers.cloudflare.com/vectorize/platform/pricing/
- Workers limits: https://developers.cloudflare.com/workers/platform/limits/
- D1 limits: https://developers.cloudflare.com/d1/platform/limits/ ; pricing: https://developers.cloudflare.com/d1/platform/pricing/
- Containers pricing: https://developers.cloudflare.com/containers/pricing/
- Workers AI models: https://developers.cloudflare.com/workers-ai/models/
- Qwen3 Embedding (MRL): https://arxiv.org/abs/2506.05176
- NoLiMa (long-context degradation): https://arxiv.org/abs/2502.05167
- Sufficient Context (abstention): https://arxiv.org/abs/2411.06037

## File

- `experiments/G/common.py`: corpus/chunking giống C, cache query embedding, chia dev/holdout.
- `g1_context.py` → `g1_context.json`: chính sách ngữ cảnh, MRL dims, chọn `delta`.
- `g1b_union.py`, `g1c_shortdoc.py`, `g1d_escalate.py` → `.json`: exploratory.
- `g2_postproc.py` → `g2_postproc.json`: R1/R2 trên output C/D, cổng từ chối.
- `g3_latency.py` → `g3_latency.json`, `g3_fts.sqlite`: FTS5, latency embedding.
