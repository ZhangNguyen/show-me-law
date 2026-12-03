# Debate 2, vòng 1: Agent F (ưu tiên độ chính xác và đúng hiệu lực)

Ngày: 2026-11-26. Không đọc `C:\AI\RAG` và `04_method_debate.md`. Code và số đo thô ở `C:\AI\LegalRAG\experiments\F\`. Chi phí trả phí của vòng này: **0,00004 USD** (embedding 99 câu hỏi bằng qwen3-embedding-8b, cache ở `qemb.npz`). **Không gọi LLM sinh câu trả lời.**

**Quy ước:** **[ĐO]** là số đo thật trên `data/raw` và bộ eval. **[ƯT]** là ước tính. **[ĐO-C]** là output LLM thật của C (debate 1) được chấm lại.

**Chia dev/holdout** (`common.py`): mỗi category sắp id theo sha1, xen kẽ dev/holdout. Bộ complex có 17 câu dev và 14 câu holdout (holdout gồm 12 câu có đáp án và 2 câu unanswerable). Bộ v2 có 35 câu dev và 33 câu holdout. Mọi tham số và luật mới đều chỉ chỉnh khi nhìn lỗi trên **dev**. Holdout được chạy một lần và báo nguyên trạng.

---

## 0. Tóm tắt luận điểm

Đường chính của 05 (dense cấp Điều, regex số hiệu) đủ tốt cho câu đơn văn bản. Năm nhược điểm của bộ câu khó sửa được bằng **cơ chế tất định ở bước ingest và bước ghép ngữ cảnh**. Các cơ chế này không thêm lời gọi LLM, chỉ tốn khoảng 20–35 ms CPU. Kết quả đo:

| Nhược điểm | Cơ chế đề xuất | Trước → sau | Dev / holdout |
|---|---|---|---|
| 3. Bảng/phụ lục | Cây node gồm văn bản con, Phụ lục, Mục, dòng bảng, chú thích VBHN. Nhãn trích dẫn sinh tất định từ node | Đoạn gold nằm trong node cho đúng nhãn: C-chunker 175/196 → **196/196** [ĐO]. table_appendix: 3/18 → 18/18 | Có 2 luật được thêm sau khi xem 3 lỗi (xem §E1) |
| 3 + 2. Nhãn trích dẫn | Luật A: trích dẫn Phụ lục/Danh mục được đổi về Điều ban hành phụ lục, giữ thêm path | Trên output LLM thật của C ở bộ complex: cite Điều cov 0,633 → **0,772**, precision 0,764 → **0,909**. v2 không đổi [ĐO-C] | Holdout: cov 0,701 → 0,764 |
| 1. Nhiều văn bản / sửa đổi / mục sâu | P5: chọn tài liệu theo điểm văn bản, kéo văn bản liên quan theo số hiệu, kèm các thao tác sửa đổi, BM25 chọn Mục trong văn bản dài | Ngữ cảnh chứa đủ mọi đoạn gold: P0 (C) 11/15 → **15/15** ở dev; 10/12 → **11/12** ở holdout; v2 vẫn 68/68 [ĐO] | Holdout chỉ hơn 1 câu, bằng chứng còn yếu |
| 4. Từ chối | Cổng 3 vùng theo s1 (cosine tốt nhất), cộng kiểm phạm vi tỉnh tất định | Holdout: từ chối đúng 38/47, từ chối nhầm 4/45 (ngưỡng đơn 0,62). Kiểm phạm vi: 4/4 đúng, 0 từ chối nhầm. Unanswerable thật: 4/4 [ĐO] | Ngưỡng chọn trên dev |
| 5. Relations | Trích "strict" theo vùng (5 luật) + trường `scope` (whole/partial) + hàng chờ | Precision: regex của C ~55% → v1 34/40 → **v2 29/30 trên mẫu mới**. Recall số hiệu gold 46/51 (regex của C 50/51) [ĐO, nhãn do agent tự gán] | v2 sửa 4 loại bug thấy ở mẫu v1 |
| Hạ tầng | Vectorize giới hạn 1536 chiều; qwen3-8b có 4096 chiều → cắt MRL | 1024 chiều: recall@5 Điều 0,968/0,959 so với 0,938/0,959 ở 4096 chiều; P5 không đổi [ĐO] | Có |

**Cơ chế tôi tự cắt vì số đo không ủng hộ:**
- Luật F, tự thêm citation theo số/ngày trong câu trả lời: complex chỉ tăng +0,027 cov, nhưng precision v2 giảm từ 0,943 xuống 0,875.
- Tín hiệu "độ phủ từ khóa" cho việc từ chối: kém s1, không cộng thêm giá trị.
- Đọc nguyên văn bản làm mặc định: WK có cùng độ đủ ngữ cảnh với P5 nhưng tốn 3–5 lần token.

---

## 1. Thí nghiệm (tất cả 0 LLM)

### E1. Cây văn bản và khả năng trích dẫn (`tree.py`, `exp_f1_citability.py`, `exp_f1b_sanity.py`)

**Parser:**
- Đọc `document.xml` bằng ElementTree theo đúng thứ tự `w:p`/`w:tbl`.
- Bảng dữ liệu được ghi thành dòng `‖ c1 | c2 | …` và khử lặp ô gộp. Bảng bố cục (≤2×2) được giữ dạng dòng thường.
- Thân văn bản kết thúc ở "Nơi nhận", khối chữ ký "TM./KT./Q./TL." hoặc "PHỤ LỤC".
- Phần sau đó là văn bản con hoặc Phụ lục (QUY ĐỊNH/QUY CHẾ/DANH MỤC/CHIẾN LƯỢC…). Trong đó có Mục (I/A/1./1.1), dòng bảng (STT, mã TTHC) và Điều riêng của văn bản con.
- Chú thích VBHN `[n]` được gắn vào Điều mang dấu `[n]`.

**Nhãn trích dẫn theo quy ước gold:**
- Điều của văn bản con giữ số của chính nó.
- Phụ lục, Mục, dòng bảng trỏ về **Điều ban hành phụ lục** (Điều đầu tiên của thân QĐ có cụm "kèm theo/Phụ lục/Danh mục/Công bố/phê duyệt"), kèm `path` để hiển thị, ví dụ `563/QĐ-BYT › Phụ lục I › STT 4 (mã 10.0260.0399)`.

**Kết quả [ĐO]:**
- Thời gian và quy mô: 108 file parse trong **0,97 s**. Tạo ra 1162 Điều, 99 phụ lục/văn bản con, 956 Mục, 1744 dòng bảng và 354 chú thích.
- Cách đo: lấy mỗi đoạn excerpt gold (196 đoạn, v2 + complex). Một đoạn đạt khi nó nằm trọn trong một node **và** nhãn sinh tất định của node khớp gold:

| Tập | F tree | C chunker |
|---|---|---|
| complex/table_appendix | **18/18** | 3/18 |
| complex/multi_doc | 28/28 | 24/28 |
| complex/validity_reasoning | 14/14 | 13/14 |
| v2 (105 đoạn) | 105/105 | 104/105 |
| **Tổng** | **196/196** | 175/196 |

**Trung thực:**
- Bản đầu đạt 191/196. Tôi thêm 2 luật cấu trúc tổng quát sau khi xem 3 lỗi: chữ ký "KT. CHỦ TỊCH" không có dòng "Nơi nhận", và chú thích VBHN phải trỏ về Điều chứa marker.
- Vì vậy 196/196 là số **sau khi chỉnh trên chính tập này**.
- Kiểm cấu trúc trên cả 108 file: 0 cờ ở 51 file không thuộc bộ eval. Có 11 cờ ở file thuộc eval:
  - 7 cờ "Điều lặp số" trong VBHN;
  - 4 cờ "Điều quá dài" (438/423 QĐ-TTg: Chiến lược nằm thẳng trong Điều 1; 11/2026 Điều 20; 74/NĐ-CP Điều 18). **Chưa tách Mục bên trong Điều của thân chính.** Đây là nguyên nhân còn lại của cx_md_04.

### E2. Ngữ cảnh đủ hay không (`exp_f2_context.py`)

Thước đo: ngữ cảnh chứa **mọi** đoạn excerpt gold (so khớp chuỗi sau chuẩn hóa) và số token (ký tự/3, cùng quy ước với C). Index là dense cấp Điều của C (qwen3-8b, có cache).

**Các policy:**
- P0: mặc định của C (top-5 Điều, cộng ≤3 Điều dẫn chiếu, chú thích, header của 2 văn bản).
- P1: chọn văn bản theo điểm. Văn bản thứ 2–3 được lấy nếu điểm tốt nhất của nó ≥ s1 − 0,04. Mỗi văn bản lấy top-3 (văn bản đầu) hoặc top-2 Điều, cộng header, **Điều hiệu lực** và **Điều ban hành**.
- P2: P1 cộng **kéo văn bản trong kho có dẫn chiếu qua lại bằng số hiệu** (ngưỡng s1 − 0,12, tối đa 4 văn bản).
- P3: P2, nhưng văn bản ≤12k ký tự thì đọc nguyên văn.
- P4: P3 cộng **danh sách thao tác sửa đổi** ("Sửa đổi/Bổ sung/Thay thế/Bãi bỏ…") của văn bản có trích yếu là sửa đổi.
- P5: P4 cộng **BM25 trong từng văn bản đã chọn** để lấy 2 node Mục/Điều/Phụ lục tốt nhất.
- W1/WK: nguyên văn bản top-1 / nguyên văn mọi văn bản P2 chọn.

| [ĐO] | P0 (C) | P2 | P5 | WK (đọc nguyên văn) |
|---|---|---|---|---|
| complex dev (15) | 11/15, 4,2k tok | 13/15, 3,9k | **15/15**, 4,8k (p90 7,2k) | 15/15, 16,2k (p90 37k) |
| complex holdout (12) | 10/12, 3,9k | 11/12, 3,3k | **11/12**, 4,3k (p90 6,9k) | 11/12, 11,3k |
| v2 dev (35) | 35/35, 3,7k | 35/35, 2,9k | 35/35, 3,6k | 35/35, 20,8k |
| v2 holdout (33) | 33/33, 3,6k | 32/33 | **33/33**, 3,7k | 33/33, 18,1k |

Theo category (complex, P0 → P5): multi_doc 2/6 → 5/6; validity_reasoning 3/5 → 5/5; các nhóm khác giữ 100%.

- **Còn sai:** cx_md_04 (holdout), mục sâu trong Chiến lược nằm ở Điều 1 của QĐ 438. Cả WK cũng sai, nên lỗi nằm ở bước **chọn văn bản**, không phải độ dài ngữ cảnh. Tôi chưa chẩn đoán sâu để không nhiễm holdout.
- **Latency phần tất định:** p50 22 ms, p95 34 ms cho mọi policy trong bộ nhớ (Python, máy dev) [ĐO]. Trên Cloudflare, chi phí chính là 2–3 lần gọi D1 batch, khoảng 20–60 ms [ƯT].
- **Nguồn gốc các bước:** P4 (cx_vr_02) và P5 (cx_md_05) được thiết kế sau khi xem lỗi **dev**. Holdout chỉ chứng minh +1 câu so với P0 (10 → 11/12). Cần câu hỏi mới để khẳng định.

### E3. Cổng từ chối (`exp_f3_abstain.py`)

**Dữ liệu:**
- Âm thật: 4 câu unanswerable.
- Âm tổng hợp **LODO**: chạy lại từng câu có đáp án sau khi xóa các văn bản gold khỏi kho. Có thể có nhiễu nhãn nếu văn bản khác cũng trả lời được.
- Dương: 95 câu có đáp án.

**Phân bố s1 (p5/p50/p95):** dương 0,62/0,77/0,87; LODO 0,37/0,51/0,68; unanswerable thật 0,48–0,67.

**Kết quả:**

| [ĐO] | dev: từ chối nhầm / từ chối đúng | holdout: từ chối nhầm / từ chối đúng | unanswerable thật |
|---|---|---|---|
| s1 < 0,62 (chọn trên dev, FR ≤5%) | 1/50 / 42/52 | **4/45 (8,9%)** / 37/47 | 3/4 |
| + kiểm phạm vi tỉnh | 1/50 / 44/52 | 4/45 / **38/47** | **4/4** |
| chỉ kiểm phạm vi | 0/50 / 2/52 | 0/45 / 2/47 | 1/4 (cx_un_04: Hà Nội vs QĐ TP.HCM) |
| 3 vùng: từ chối nếu s1 < 0,50 hoặc lệch tỉnh; "thấp" nếu 0,50–0,62 | | holdout dương: 41 thường / 3 thấp / **1 từ chối**; holdout âm: 22 từ chối / 16 thấp / 9 thường | |

**Kiểm phạm vi tỉnh:**
- Dùng danh sách 34 tỉnh sau sáp nhập cộng tên tỉnh cũ, so khớp không phân biệt dấu.
- Câu hỏi nêu tỉnh P mà mọi văn bản được chọn đều là văn bản địa phương của tỉnh khác thì từ chối.
- Không có tham số để chỉnh.

**Kết luận:**
- s1 không đủ để từ chối cứng: từ chối nhầm 8,9% ở holdout.
- Thiết kế đề xuất: từ chối cứng chỉ khi s1 < 0,50 hoặc lệch phạm vi (holdout từ chối nhầm 1/45). Vùng thấp đi qua LLM với ngữ cảnh mở rộng và kiểm quote bắt buộc.
- Ngưỡng 0,50 được chọn khi nhìn phân bố gộp, nên phải hiệu chỉnh lại khi đổi số chiều (xem E6).

### E4. Relations "strict" (`exp_f4_relations.py`, `f4_labels_v1.json`, `f4_labels_v2.json`)

**5 luật, mỗi cạnh giữ dòng nguồn:**
- R1: danh sách "được sửa đổi, bổ sung bởi:" ở header VBHN.
- R2: câu thay thế/bãi bỏ/hết hiệu lực trong Điều cuối hoặc Điều hiệu lực, có kế thừa danh sách "…sau:".
- R3: văn bản có trích yếu "BÃI BỎ".
- R4: trích yếu "SỬA ĐỔI, BỔ SUNG" (chỉ lấy số hiệu đầu tiên).
- R5: chú thích VBHN gắn ở mức Điều.

Thêm trường `scope` (whole/partial). Mọi thứ khác regex thấy được đưa vào **hàng chờ**.

**Kết quả [ĐO]:**
- 408 cạnh strict, 348 ứng viên vào hàng chờ.
- Recall số hiệu trong đáp án gold: v2 46/51; complex validity 3/3.

**Precision.** Nhãn do agent F tự gán (là LLM). Tôi đọc dòng nguồn và Điều xung quanh. **Chưa có người duyệt.**
- v1, 40 cạnh: đúng loại/chiều/đối tượng 34/40. Trong đó 8 cạnh đúng nhưng chỉ một phần (lúc đó chưa có trường scope). Có 6 cạnh sai, thuộc 4 loại bug:
  - lấy số hiệu thứ 2 trong trích yếu;
  - nhầm cấp danh sách;
  - "QĐ công bố TTHC bị bãi bỏ" bị coi là bãi bỏ văn bản;
  - câu lịch sử sửa đổi trong VBHN.
- v2 (đã sửa 4 bug), **mẫu mới 30 cạnh**, không trùng mẫu v1: đúng chính xác 29/30. 1 lỗi là phạm vi "trừ khoản…". Mẫu nghiêng về R5 (14/30), nên khoảng tin cậy rộng (Wilson 95% khoảng 0,83–0,99).

**Vấn đề còn mở:** trong VBHN, chủ thể bãi bỏ phải là luật/nghị định gốc chứ không phải số VBHN. Cần thêm luật gán chủ thể.

### E5. Hoàn thiện citation sau khi sinh (`exp_f5_citefill.py`)

Áp lên output LLM thật của C (25 câu complex đã trả lời, 68 câu v2). Precision ở đây là tỉ lệ cited refs có văn bản+Điều nằm trong gold.

| [ĐO-C] | complex cov Điều / precision | complex holdout cov | v2 cov / precision |
|---|---|---|---|
| Gốc (C) | 0,633 / 0,764 | 0,701 | 0,978 / 0,943 |
| + Luật A (phụ lục → Điều ban hành) | **0,772 / 0,909** | 0,764 | 0,978 / **0,943** |
| + Luật F (gắn số/ngày trong câu trả lời) | 0,799 / 0,902 | 0,785 | 0,978 / **0,875** ↓ |

→ **Giữ luật A, bỏ luật F.** Luật F chỉ được hiện như "căn cứ liên quan" và không tính là trích dẫn.

validity_reasoning không tăng (0,43). Lỗi ở đây là retrieval của C không lấy được Điều 1/Điều 2. P2–P5 đã sửa ở mức ngữ cảnh (E2), nhưng chưa chạy LLM nên chưa có số end-to-end.

### E6. Giới hạn 1536 chiều của Vectorize (`exp_f6_mrl.py`)

Vectorize nhận tối đa 1536 chiều (https://developers.cloudflare.com/vectorize/platform/limits/). qwen3-embedding-8b cho 4096 chiều và được huấn luyện Matryoshka (Qwen3 Embedding, arXiv 2506.05176; MRL, arXiv 2205.13147).

Cắt tiền tố rồi chuẩn hóa lại [ĐO]:

| Chiều | recall@5 Điều dev / holdout | P5 đủ ngữ cảnh dev / holdout |
|---|---|---|
| 4096 | 0,938 / 0,959 | 50/50 / 44/45 |
| 1536 | 0,958 / 0,954 | 49/50 / 44/45 |
| 1024 | 0,968 / 0,959 | 49/50 / 44/45 |
| 768 | 0,968 / 0,959 | 50/50 / 44/45 |
| 256 | 0,948 / 0,959 | 49/50 / 44/45 |

→ **Chọn 1024 chiều.** Index rẻ hơn 4 lần và trong phạm vi nhiễu không mất chất lượng. Các ngưỡng s1 và DELTA phải hiệu chỉnh lại ở 1024 chiều.

---

## 2. Pipeline đề xuất (8 thành phần)

### 1. Phát hiện văn bản mới và thông báo
- **Cơ chế:**
  - Cron Worker poll `congbao.chinhphu.vn/cac-van-ban-moi-ban-hanh.rss` mỗi giờ trong giờ hành chính, mỗi 6 giờ ngoài giờ. Dùng `If-Modified-Since`, UA minh bạch (theo 03).
  - Item mới (chưa có `source_id`) được đẩy vào Queue.
  - Sau khi ingest **và** relations strict đã chạy, fan-out thông báo theo `subscriptions`: mặc định gửi digest; nếu văn bản mới bãi bỏ/sửa đổi văn bản người dùng theo dõi thì gửi ngay.
- **Schema:** `source_docs(source, source_id, url, so_hieu_norm, title, loai, co_quan, ngay_ban_hanh, ngay_dang, content_hash, status, first_seen)`; `subscriptions(user_id, so_hieu[], co_quan[], tinh[], linh_vuc[], kenh)`; `notifications`.
- **Latency/chi phí:** Cron khoảng 0 USD. Văn bản xuất hiện trên app trong vòng ≤1 giờ cộng thời gian ingest [ƯT].
- **Tăng dần:** khóa là số hiệu chuẩn hóa cộng `content_hash`. Đính chính tạo phiên bản mới, không ghi đè.
- **Rủi ro:** Công báo đăng trễ sau ngày ký; RSS đổi định dạng (cảnh báo khi 0 item 48 giờ liền); nguồn vbpl chưa có API chính thức.

### 2. Tải và parse thành cây
- **Cơ chế:**
  - Container Python 1 GiB. docx dùng `tree.py`. HTML Công báo đổi `<p>/<table>` sang cùng chuỗi dòng `(text, is_row)` rồi dùng chung state machine. PDF có text dùng text layer; PDF scan qua OCR (02) và gắn cờ `ocr=1`, không tự động công bố trích dẫn trước khi duyệt.
  - Node gồm: preamble, Điều (kể cả của văn bản con), appendix/văn bản kèm theo, section (Phần/Mục/1.1), dòng bảng (STT, mã TTHC, dòng tiêu đề), footnote VBHN, prose (văn bản không có Điều), tail.
  - Mỗi node sinh **nhãn trích dẫn tất định**: `doc_number`, `article` (theo quy ước Điều ban hành cho phụ lục), `clause`, `path`.
- **Cần thêm ở vòng sau:**
  - Tách Mục bên trong Điều dài của thân chính (Chiến lược/Đề án nằm thẳng trong Điều 1; nguyên nhân của md_04).
  - Theo dõi trạng thái "trong ngoặc kép" cho NĐ/TT sửa đổi (01 §B3.7).
  - Xử lý Điều lặp số trong VBHN (7 cờ).
- **Schema:** cây JSON lưu ở R2 `trees/{doc_id}.json`; bản gốc ở `raw/{doc_id}.{docx|html|pdf}`.
- **Latency:** **9 ms/văn bản** (0,97 s/108 file) [ĐO].
- **Tăng dần:** parse từng văn bản, không phụ thuộc văn bản khác.
- **Rủi ro:** bố cục lạ, như phụ lục trước chữ ký hoặc bảng dọc. Có kiểm cấu trúc tự động (`exp_f1b_sanity.py`); văn bản có cờ vào hàng duyệt.

### 3. Hiệu lực và quan hệ
- **Cơ chế:**
  - Relations strict (E4) được tự chấp nhận (`verified='rule'`). Ứng viên regex (khoảng 3/văn bản) vào hàng chờ: LLM xác nhận **1 lần lúc ingest**, gói mọi ứng viên của văn bản trong 1 request (khoảng 1–2k token, khoảng 0,0003 USD/văn bản [ƯT]). Kết quả LLM chưa đủ tin cậy thì chuyển người duyệt.
  - Mô hình phiên bản (lấy từ 04): `doc_versions(doc_id, valid_from, valid_to, status, superseded_by)` và `node_versions(node_id, valid_from, valid_to, changed_by_doc, changed_by_node)`. `valid_from` lấy từ Điều hiệu lực (ngày cụ thể, "kể từ ngày ký", có thể hồi tố như 367/QĐ-UBND).
  - Truy vấn mang `as_of`, mặc định là hôm nay.
  - **Chỉ cạnh có `scope='whole'` và `verified` mới được đặt status = hết hiệu lực.** Cạnh `partial` gắn ở mức node khi xác định được Điều/khoản đích; nếu không, chỉ hiện cảnh báo kèm dòng nguồn.
  - VBHN dùng để hiển thị và tìm kiếm. Trích dẫn pháp lý trỏ văn bản gốc, kèm văn bản sửa đổi lấy từ chú thích R5 (ví dụ: "Điều 8 Luật 30/2013/QH13, khoản 3 được sửa bởi Luật 98/2025/QH15"), đồng thời hiện số VBHN.
- **Cần xử lý:** quy ước này **lệch với gold hiện tại** (gold trích số VBHN). Cần orchestrator quyết định và sửa score/gold.
- **Schema:** `relations(id, subj_doc, subj_node, type{amends, amended_by, replaces, repeals, repealed_by, consolidates, continues}, obj_doc, obj_node, scope, effective_date, rule, verified{rule, llm, human, pending}, src_line, src_node)`.
- **Tăng dần:**
  - Văn bản mới A có cạnh tới B: đóng `valid_to` của B hoặc của node của B.
  - Xóa cache câu trả lời nào có trích dẫn B (thành phần 8).
  - Đẩy thông báo cho người theo dõi B.
- **Rủi ro:**
  - Precision tự đánh giá trên mẫu nhỏ; chưa có người duyệt.
  - Văn bản đích không có trong kho (cx_vr_01/03): ghi `obj_doc` là "ngoài kho" và trả lời "theo văn bản A trong kho…".
  - Sai chủ thể trong VBHN.

### 4. Index và lưu trữ
- **D1:**
  - `documents` (danh mục, có tỉnh, loại, cơ quan, cấp ban hành, status).
  - `nodes(id, doc_id, parent_id, kind, label, path, cite_article, cite_clause, text, ord, hash)`.
  - `node_fts` dùng FTS5 trên label + text + trích yếu, cho 2 việc: chạy song song với dense, và BM25 trong văn bản cho bước P5.
  - `relations`, `doc_versions`, `node_versions`, `source_docs`.
  - Kho hiện tại khoảng 3,4M ký tự, rất xa trần 10 GB của D1. D1 cho tối đa 1000 query/lần gọi Worker và mỗi `batch()` tính là 1 (https://developers.cloudflare.com/d1/platform/limits/).
- **Vectorize:**
  - Một vector cho mỗi cửa sổ ≤1500 ký tự trong Điều/Mục, tách tại ranh giới Khoản. Bảng được gom dòng thành cửa sổ, mỗi cửa sổ lặp lại dòng tiêu đề bảng.
  - Prefix "số hiệu + loại + trích yếu + path".
  - **1024 chiều (MRL)**.
  - Metadata: `doc_id, node_id, status, tinh, loai, cap`. Có metadata index cho status/tinh/loai (tối đa 10 index).
  - Gọi topK 50 không kèm values (giới hạn 50 khi có metadata, 100 khi không), rồi lấy node từ D1 bằng batch.
- **Embedding:** lúc ingest gọi OpenRouter qwen3-embedding-8b rồi cắt 1024 chiều. Embed toàn kho tốn 0,011 USD [ĐO, 05], tức khoảng 0,0001 USD/văn bản.
  - Chưa embed dòng bảng theo cửa sổ: ngân sách vòng này không cho embed corpus. Hiện dòng bảng được tìm bằng FTS5.
- **Tăng dần:**
  - Upsert các node của văn bản. Xóa vector theo `node_id` khi parse lại.
  - Không có bước rebuild toàn cục. FTS5 được cập nhật bằng trigger.
- **Rủi ro:** đổi model embedding phải embed lại toàn kho (khoảng 0,01 USD, rẻ); chưa đo latency thật của Vectorize/D1 từ Worker.

### 5. Định tuyến và tìm kiếm
1. **Có số hiệu hoặc "Điều N":** regex tra thẳng D1 (05). Nếu câu hỏi còn ý khác ngoài văn bản nêu tên thì vẫn chạy bước 2, với văn bản nêu tên được ưu tiên.
2. **Không có số hiệu:**
   - Chạy song song embed (timeout 1,5 s) với FTS5.
   - Dense được thì xếp hạng văn bản theo cosine tốt nhất. Timeout thì dùng FTS5, và câu trả lời bị hạ một mức tin cậy.
3. **Nhiều văn bản:**
   - Phát hiện bằng khoảng cách điểm giữa các văn bản (P1), cộng việc kéo văn bản dẫn chiếu qua lại (P2).
   - **Không tách câu hỏi con bằng LLM**: chưa có số đo chứng minh, và P5 đã đạt 5/6 multi_doc mà không cần.
4. **Phạm vi:** kiểm tỉnh tất định (E3). Lọc theo `status` và `as_of` ở metadata.
5. **Mơ hồ hoặc độ tin cậy thấp** (s1 trong vùng "thấp"):
   - Router LLM chọn trong top-30 danh mục (của D), hoặc hỏi lại người dùng nếu nhiều tỉnh/đối tượng cùng khớp.
   - s1 < 0,50 hoặc lệch tỉnh: từ chối, kèm danh sách văn bản gần nhất.

**Latency:**
- Embed qua OpenRouter: p50 3,35 s, p95 8 s [ĐO, 05, máy dev]. Đây là nút cổ chai.
- Đề xuất đo ở vòng 2:
  - embed từ Worker;
  - cache embedding câu hỏi trong KV;
  - Workers AI `qwen3-embedding-0.6b`/`bge-m3` ở edge (có trong danh sách model: https://developers.cloudflare.com/workers-ai/models/). Phương án này phải embed lại kho và chạy lại E2/E6 trước khi chấp nhận.

### 6. Ghép ngữ cảnh (P5)
Thành phần ngữ cảnh:
- **Theo văn bản:** ≤4 văn bản. Mỗi văn bản gồm header (trích yếu, căn cứ, khối "được sửa đổi bởi"), Điều ban hành, Điều hiệu lực, top-3 hoặc top-2 Điều (ưu tiên cửa sổ đã truy hồi), Điều dẫn chiếu trong văn bản (≤3), chú thích VBHN.
- **Văn bản ngắn** (≤12k ký tự): đọc nguyên văn.
- **Văn bản sửa đổi:** thêm danh sách thao tác sửa đổi.
- **Văn bản dài:** BM25 lấy 2 node Mục/Phụ lục.
- **Relations liên quan:** chèn dưới dạng khối "TÌNH TRẠNG HIỆU LỰC (as_of)", kèm dòng nguồn.
- **Nhãn:** mỗi đoạn mang `node_id` và nhãn tất định.

Số đo:
- Token: trung bình 3,6k (v2) đến 4,8k (complex dev), p90 ≤7,3k [ĐO].
- Chi phí LLM khoảng 0,002–0,003 USD/câu, TTFT khoảng 1–4,5 s [ƯT, từ mô hình latency của 05].
- **Đọc nguyên văn bản** chỉ dùng khi:
  - câu hỏi ở mức văn bản ("quy định những gì", "hợp nhất những văn bản nào");
  - **hoặc** retry sau khi kiểm chứng thất bại.
  
  WK không đủ ngữ cảnh hơn P5 trên tập này mà tốn 3–5 lần token (E2).

### 7. Sinh câu trả lời và kiểm chứng
- **Output LLM** (JSON có schema): `answer`, `claims[{text, node_id, quote}]`, `insufficient: bool`. LLM **không tự viết nhãn trích dẫn**: nó chỉ chọn `node_id`, còn nhãn (kể cả `Phụ lục I › STT 4` và Điều ban hành) được sinh từ node. Cách này xóa tận gốc lỗi quy ước nhãn (luật A trở thành mặc định).
- **Kiểm chứng tất định, khoảng <10 ms [ƯT]:**
  1. `node_id` phải nằm trong ngữ cảnh.
  2. `quote` phải là chuỗi con của node sau chuẩn hóa (so khớp nguyên văn, theo D).
  3. Mọi số, ngày, tiền trong `answer` phải xuất hiện trong một quote hoặc node đã trích. Không có thì gắn cờ, không tự thêm citation (bài học từ luật F).
  4. Node trích dẫn có `valid_to ≤ as_of` hoặc dính cạnh `repealed_by` đã xác minh: chặn và nêu văn bản thay thế; cạnh `partial` hoặc `pending`: gắn cảnh báo.
  5. Câu có ngày hiệu lực: kèm Điều hiệu lực nếu Điều đó có trong ngữ cảnh. Luật này dựa trên node đã chọn, không dựa trên so khớp chuỗi.
- **Thất bại:** gọi lại 1 lần với ngữ cảnh WK. Vẫn sai hoặc `insufficient=true` thì từ chối có lý do, kèm văn bản gần nhất.
- **Streaming:**
  - Stream phần chữ ngay.
  - Mỗi claim được kiểm khi đối tượng JSON của nó đóng (parse tăng dần). Thẻ trích dẫn chỉ hiện sau khi qua kiểm.
  - Nếu kiểm thất bại sau khi chữ đã hiện: hiện banner "đang kiểm lại" và thay câu trả lời. Cần đo tần suất; mục tiêu <3%.
- **Rủi ro:**
  - JSON stream của model free không ổn định.
  - Kiểm quote không bắt được trường hợp trích đúng nhưng suy luận sai. Phần này cần judge (thành phần 8).

### 8. Cache, quan sát, đánh giá liên tục, vận hành
- **Cache:**
  - KV cho embedding câu hỏi (khóa: hash câu hỏi chuẩn hóa).
  - D1 `answer_cache(q_hash, as_of_bucket, corpus_ver, answer_json, node_ids[])`. Ingest hoặc quan hệ mới chạm node nào thì xóa các câu trả lời chứa node đó (lấy từ 04).
- **Log mỗi request** (D1 hoặc Analytics Engine): route, s1, vùng tin cậy, văn bản đã chọn, token, kết quả từng bước kiểm, retry, latency từng chặng (embed / Vectorize / D1 / TTFT / tổng).
- **Đánh giá:**
  - **Hằng đêm, 0 LLM:** E1 (khả năng trích dẫn), E2 (độ đủ ngữ cảnh P5), E3 (cổng từ chối, LODO), E4 (đếm relations), parser sanity, chạy trên dev. Hồi quy quá 1 câu thì chặn deploy.
  - **Mỗi release:** holdout cộng LLM end-to-end **từng câu một** bằng model trả phí, đo TTFT thật.
  - **Hằng tuần:** LLM-judge chấm nội dung trên mẫu 30 câu, kèm kiểm tay 10 câu.
  - **Bộ câu mới hằng quý:** do agent hoặc người độc lập viết. Cần ngay: câu Chiến lược/Đề án, câu bảng nhiều dòng, câu as_of trong quá khứ, câu unanswerable thật (hiện chỉ có 4).
- **Vận hành:**
  - Container chỉ chạy lúc ingest; đường truy vấn hoàn toàn nằm trên Worker.
  - Chi phí: khoảng 0,002–0,003 USD/câu LLM, khoảng 0,0004 USD/văn bản ingest (embed cộng xác nhận relations) [ƯT].
  - Giới hạn cần tôn trọng: D1 1000 query/lần gọi; Vectorize topK 50 khi có metadata; câu SQL ≤100 KB.

---

## 3. Điểm tôi bảo vệ trước G (và điều kiện để tôi bỏ)

| Cơ chế | Lý do giữ | Chi phí | Bỏ nếu |
|---|---|---|---|
| Cây node + nhãn tất định | +21/196 đoạn trích dẫn được; là nền của luật A và kiểm quote | 9 ms/văn bản lúc ingest | Có cách khác đạt ≥195/196 với ít code hơn |
| P5 (P1–P5) | complex 21/27 → 26/27 câu đủ ngữ cảnh; v2 không mất | +0 LLM, khoảng 20–35 ms, +15% token ở complex | Holdout mới không thấy chênh so với P0 |
| Relations strict + scope + hàng chờ | Tránh tự đánh dấu "hết hiệu lực" sai (regex ~55%) | 1 lời gọi LLM/văn bản lúc ingest | Có nguồn hiệu lực chính thức (API vbpl) |
| Cổng 3 vùng + kiểm phạm vi | 4/4 unanswerable thật; từ chối cứng nhầm 1/45 ở holdout | 0 | Một LLM-judge rẻ hơn mà đo tốt hơn |
| Đọc nguyên văn bản | **Không bảo vệ làm mặc định**; chỉ dùng cho câu mức văn bản hoặc retry | | |

**Việc của vòng 2:**
- Tách Mục trong Điều dài và chẩn đoán md_04 trên câu mới.
- Hiệu chỉnh lại các ngưỡng ở 1024 chiều.
- Chạy LLM từng câu với P5 trên holdout complex khi quota reset (≤3 request; gộp không được nên ưu tiên câu multi_doc/validity).
- Đề xuất sửa gold/score cho trích dẫn phụ lục (`article` + `path`) và quy ước VBHN.

## Nguồn
- Cloudflare Vectorize limits: https://developers.cloudflare.com/vectorize/platform/limits/
- Cloudflare D1 limits: https://developers.cloudflare.com/d1/platform/limits/
- Workers AI models: https://developers.cloudflare.com/workers-ai/models/
- Qwen3 Embedding (MRL dims): https://arxiv.org/abs/2506.05176
- Matryoshka Representation Learning: https://arxiv.org/abs/2205.13147
- Sufficient Context (context sufficiency, selective generation), ICLR 2025: https://arxiv.org/abs/2411.06037
- Hallucination in legal RAG tools (lý do kiểm quote/citation tất định): https://arxiv.org/abs/2405.20362
- Debate 1: `docs/research/05_method_debate_clean.md`; nguồn tin Công báo: `docs/research/03_source_tracking.md`; cấu trúc: `01_document_structure.md`.

## File
`C:\AI\LegalRAG\experiments\F\`:
- Code: `common.py`, `tree.py`, `exp_f1_citability.py`, `exp_f1b_sanity.py`, `exp_f2_context.py`, `exp_f3_abstain.py`, `exp_f4_relations.py`, `exp_f5_citefill.py`, `exp_f6_mrl.py`.
- Kết quả: `f1_citability.json`, `f1b_sanity.json`, `f2_context.json`, `f3_abstain.json`, `f4_relations.json`, `f4_labels_v1.json`, `f4_labels_v2.json`, `f5_citefill.json`, `f5_ruleA_only.txt`, `f6_mrl.json`.
- `c_copy/`: bản copy code của C. Đã sửa đúng một dòng: đường dẫn cache embedding trỏ về C, chỉ đọc.
