# LegalRAG v1: Design

Ngày: 2026-11-30, **sửa lần 2 ngày 2026-12-02** (giai đoạn 0, sau debate 5–6), **sửa lần 3 ngày 2026-12-03** (chỉnh theo code đã đo, thêm chế độ demo và số đo spike, §13). Trạng thái: **người dùng cho phép sửa và lập plan không cần duyệt lại (2026-12-03)**; chưa viết code app. Các thay đổi so với bản đầu được liệt kê ở §12.

Nguồn quyết định và số đo:
- `docs/research/01`, `03`, `05`–`13`
- `docs/research/debate2/{F,G}_round2.md`
- `docs/research/debate3/`, `debate4/`, `debate5/`, `debate6/` (gồm `PREREG_holdout5/6/7.md`)
- Nhật ký số đo: `docs/research/RESULTS_LOG.md`

Nhãn số liệu: **[ĐO]** là đo thật, **[ƯT]** là ước tính. Đề mục có ghi **(đề xuất của tôi)** là chỗ tôi tự chốt; người dùng nên soát lại các chỗ này.

---

## 1. Mục đích

App hỏi đáp văn bản pháp luật Việt Nam. Câu trả lời phải **trích đúng văn bản, Điều, Khoản** và **đúng bản còn hiệu lực**. App phản hồi nhanh, tự phát hiện văn bản mới và cập nhật kho tăng dần.

Người dùng là người cần tra cứu nhanh một quy định cụ thể và cần trích dẫn để kiểm lại nguyên văn. Lý do dự án được làm lại từ đầu: hệ thống cũ không đo được chất lượng, và trích dẫn không đáng tin.

### Mục tiêu v1 (đủ 7 giai đoạn, người dùng chọn 2026-11-30)
1. Hỏi đáp có trích dẫn kiểm chứng được, bấm vào xem nguyên văn.
2. Cảnh báo hiệu lực, có cờ còn/hết hiệu lực theo ngày (`as_of`).
3. Phát hiện văn bản mới từ Công báo RSS, ingest tăng dần, hiện trên trang "Văn bản mới" công khai.
4. **Public hoàn toàn:** ai cũng dùng được, không có đăng nhập, không có đăng ký email.
5. Đo được chất lượng, độ trễ và chi phí liên tục: eval, log.

### Quyết định phạm vi (người dùng chọn 2026-11-30, sau builder check)
- **`as_of` chỉ gắn cờ hiệu lực.** Mỗi văn bản và mỗi node có `valid_from`/`valid_to`/`superseded_by`/`amended_by`. **Không dựng lại nguyên văn cũ** của một Điều đã bị sửa. Muốn xem bản gộp thì dùng VBHN nếu kho có.
- **Kho v1 gồm 108 văn bản hiện có cộng những gì RSS đưa về sau.** Không nạp lùi văn bản cũ. Quan hệ trỏ tới văn bản ngoài kho vẫn được ghi lại, và hiển thị dạng "văn bản X (chưa có trong kho)".
- **Public hoàn toàn, không có email** (người dùng chốt 2026-12-01 bỏ login, 2026-12-03 bỏ đăng ký email): không có tài khoản, không thu email, không lưu lịch sử hỏi. Thông báo văn bản mới chỉ hiện trên trang công khai.
- **Không có người duyệt tay.** Mọi kiểm định là tất định, LLM, hoặc chéo-kiểm giữa các agent độc lập (§5 GĐ4, §8).

### Phi mục tiêu (v1)
- Tư vấn pháp lý, hoặc suy luận ngoài nội dung kho.
- Hỗ trợ đa ngôn ngữ.
- Phân quyền nhiều tổ chức. Chỉ có người dùng thường và admin.
- Dựng lại nguyên văn theo thời điểm. Nạp lùi văn bản cũ.
- Tự host LLM hoặc dùng GPU riêng. Embedding 8b chỉ là phương án nâng cấp sau v1 (§3).

### Anti-goals (chạy được vẫn coi là hỏng)
- Trích dẫn bịa: nhãn văn bản/Điều/Khoản do LLM tự viết, hoặc đoạn trích không có trong nguyên văn.
- Trả lời theo bản đã hết hiệu lực mà không cảnh báo.
- Thêm một văn bản mà phải build lại toàn kho.
- Tự kết luận một văn bản "hết hiệu lực" từ một quan hệ chưa được xác nhận.

## 2. Ràng buộc

- **Hạ tầng:** Cloudflare: Workers, Containers (CPU, 1–4 GiB), D1, Vectorize, R2, KV, Queues, Cron, Workers AI. Không dùng Hugging Face.
- **LLM:** gọi qua OpenRouter (`OPENROUTER_API_KEY`).
  - **Model sinh câu trả lời:** `openai/gpt-6-luna`, reasoning effort low. Giá 0,10 USD cho mỗi 1M token vào, 0,50 USD cho mỗi 1M token ra. Lý do chọn ở §3.
  - **Decision model:** `typesafe/jev-1.14`, gọi qua Decisions API (`POST /api/alpha/decisions`). Giá 0,042 USD cho mỗi 1M token vào.
  - Codex (gói ChatGPT cá nhân) **chỉ dùng cho thí nghiệm và chấm điểm trên máy dev**. Không bao giờ dùng codex để phục vụ người dùng.
- **Embedding:** dùng Workers AI (§3).
- **Thứ tự ưu tiên** (người dùng chốt 2026-12-02): Perf, rồi tốc độ, rồi chi phí. **Trần chi phí là 0,005 USD/câu** (trước đây 0,003), đã tính cả tiền Jev.
- **Không đọc hay tham chiếu** dự án cũ `C:\AI\RAG`.
- **Nguồn văn bản:** Công báo (chính) và vbpl.vn (đối chiếu). **Không dùng thuvienphapluat.vn**, vì trả 403 và có rủi ro về điều khoản (`03_source_tracking.md`).
- **Kho hiện có:** 108 văn bản (.docx, năm 2026), khoảng 3,37M ký tự, 2.060 chunk [ĐO].
- **Giới hạn Cloudflare cần nhớ:**
  - Vectorize: tối đa 1.536 chiều, topK 50 khi kèm metadata.
  - D1: 100 tham số bind mỗi query.
  - Worker: 6 kết nối đồng thời mỗi invocation.

  Nguồn: `G_round2.md` §2.8. Spike phải kiểm lại.

## 3. Approaches đã cân nhắc

| Hướng | Kết quả đo | Quyết định |
|---|---|---|
| **M2-A-final:** hybrid BM25 + dense, slice → scale-up, 1 lời gọi LLM, verify v3 | Holdout3 mù: Total **8,42 ± 0,17**, Perf 8,75 [ĐO, 08]. Holdout2: 8,05 [ĐO, 07] | **Chọn** |
| M1: chỉ dense | Holdout 7,79, thấp hơn M2 [ĐO, 06] | Loại |
| M3: router LLM 2 tầng | Holdout 7,15; từ chối nhầm; +2 s [ĐO, 06] | Loại |
| M4f/M4g: mở rộng ngữ cảnh theo cấu trúc | ΔPerf +0,15 ± 0,33 (hòa), token +10% [ĐO, 08] | Loại, ghi lại làm hướng nghiên cứu |
| GraphRAG kiểu LLM | recall@5 0,75 so với 1,00; build 171 s/văn bản; đắt hơn 40–300 lần [ĐO/ƯT, 05] | Loại. Chỉ giữ đồ thị quan hệ tất định |
| CAG/long-context toàn kho, KV-cache tự host, fine-tune, JEPA | 05 §1 | Loại |
| Embedding qwen3-0.6b (Workers AI) | Holdout3 đủ ngữ cảnh 36/42 [ĐO, 09] | Loại |
| **Embedding bge-m3 (Workers AI)** | 39/42, chỉ thêm 9% token [ĐO, 09] | **Chọn** |
| Embedding qwen3-8b | 40/42 với 6,5k token. API chậm 3,35 s (p95 8 s); GPU 0,22 s [ĐO, 09] | Nâng cấp sau v1, nếu có máy chủ GPU |
| Tăng K lên 20 thay vì đổi embedding | 0.6b@K20 đạt 42/42 nhưng token +87% [ĐO, 09] | Không dùng làm mặc định |
| **K1 = M2-A-final + P2 + R** (debate 5) | holdout5 mù: ΔPerf **+0,58 ± 0,19** (3,1 SE), từ chối nhầm 20 → 4. holdout6: +0,29 ± 0,17. 0 câu kém đi [ĐO, 11, 12] | **Chọn** |
| **S-J60 = K1 + gate Jev song song** (debate 6) | Câu trả lời trùng K1 100%. p95 giảm **−0,89 s** (holdout6) và **−1,55 s** (holdout7), CI95 < 0. Chi phí 0,0034–0,0036 USD/câu [ĐO Perf, ƯT tốc độ/chi phí, 12] | **Chọn** (cấu hình v1) |
| A2/A3: truy hồi tất định mới; M2-AD; planner | Lợi gần như chỉ ở các câu đã dùng để thiết kế; vượt ràng buộc chữ đầu tiên [ĐO, debate5] | Loại |
| Rerank (cohere) | +2,15 s p50, không cải thiện rõ [ĐO, debate5] | Loại |
| Jev chọn văn bản/Điều, quyết định trả lời hay từ chối, phát hiện câu trả lời yếu | Lợi ≤ +0,18 hoặc AUC ≤ 0,65; chữ đầu tiên chậm thêm 0,87 s nếu gọi tuần tự [ĐO, 12] | Loại |
| Model sinh `gpt-6.1-terra` (medium) | ΔPerf −0,24 ± 0,14; từ chối nhầm ×3–4; khoảng 0,011 USD/câu [ĐO/ƯT, 13] | Loại |
| Model sinh `gpt-6.2-sol` (low) | ΔPerf +0,02 ± 0,13 (holdout5); khoảng 0,02 USD/câu [ĐO/ƯT, RESULTS_LOG] | Loại |
| Prompt v6 ("chỉ từ chối khi không có căn cứ") | holdout7 mù: −0,18 ± 0,11; lọt 2 câu không có đáp án [ĐO, PREREG_holdout7] | Loại |

**Vì sao chọn M2-A-final + bge-m3, và thêm P2 + R + gate Jev:**
- M2-A-final là cấu hình duy nhất vượt 8 điểm trên cả hai bộ đề mù đầu (holdout2, holdout3).
- P2 + R thắng trên holdout5 và cho kết quả dương trên holdout6, chủ yếu nhờ cứu các câu bị từ chối nhầm và câu multi_doc.
- Gate Jev giảm p95 trên 2 bộ mù mà không đổi câu trả lời.
- Index không tốn LLM và cập nhật được tăng dần. Trích dẫn được kiểm bằng code tất định.
- Khoảng 85% số câu chỉ gọi LLM 1 lần.

**Chỗ còn mất điểm** (phân tích holdout5–7, 552 lượt trả lời; RESULTS_LOG ngày 2026-12-02):
- 84% số lượt mất điểm là "ngữ cảnh đã đủ nhưng câu trả lời bị chấm thiếu". Chỉ 10% do truy hồi.
- Đáp án chuẩn trung bình khoảng 110 từ, trong khi giới hạn cũ là 60 từ. Vì vậy prompt v1 nới giới hạn lên 500 từ (§5 GĐ3).
- Một phần mất điểm là do đáp án chuẩn chứa thêm ý mà câu hỏi không hỏi. Phần này xử lý bằng luật viết bộ đề mới (§5 GĐ7).

## 4. Kiến trúc tổng thể

```
INGEST (offline/nền)                                     QUERY (đường nóng)
Cron Worker ──RSS Công báo──> Queue ──> Container Python   Browser ──> Worker TS /ask
                                         │ tải HTML/docx          │ 1. regex số hiệu → D1
                                         │ parse cây (f_tree)     │ 2. song song: Workers AI bge-m3 → Vectorize
                                         │ chunk + slice          │              + D1 FTS5 (chunk & slice)
                                         │ relations (regex+LLM)  │ 3. RRF cấp văn bản, chọn Điều, slice
                                         │ embed bge-m3 (WAI)     │ 4. ghép ngữ cảnh (ngân sách), cổng s1
                                         ▼                        │ 5. song song: luna lượt 1 (stream)
                     R2 (raw, tree JSON) · D1 · Vectorize        │              + Jev miss_en (t=0,2 s)
                                         │                        │    miss_en ≥ 0,6 → bắt đầu lượt 2 ngay
                                         └──> notifications       │ 6. verify v3; P2; R (dùng lượt 2 nếu
                                                                  │    lượt 1 báo thiếu / không có quote)
                                                                  ▼ 7. cảnh báo hiệu lực
                                                       SSE: chữ → thẻ trích dẫn đã kiểm
```

**Chia ngôn ngữ (người dùng chọn):**
- **Ingest viết bằng Python** trong Cloudflare Container (scale-to-zero). Lý do: tái dùng parser và pipeline đã kiểm chứng (`experiments/H/vendor/f_tree.py`, `g_pipeline.py`, `h_core.py`), và dùng chung code với bộ eval.
- **Query viết bằng TypeScript** trên Worker. Port logic M2 từ `h_core.py`, đối chiếu bằng test vector (§11).

## 4b. Chế độ demo (gói Cloudflare Free), người dùng chọn 2026-12-03

Bản đầu tiên chạy trên **gói Free**. Phần còn lại của spec giữ nguyên làm đích v1; ở chế độ demo thì các điểm dưới đây thay thế:
- **Không dùng Containers.** Ingest (GĐ2) chạy bằng Python trên máy dev, rồi đẩy lên D1 và Vectorize bằng `wrangler`.
- **Không dùng R2, Queues, Cron** (đề xuất của tôi). Cây văn bản và nguyên văn nằm trong bảng `nodes` của D1.
- **GĐ5 (tự phát hiện văn bản mới) hoãn lại.** Thêm văn bản bằng cách chạy tay script ingest. Mục tiêu "≤ 15 phút sau khi RSS có" không áp dụng.
- **Giới hạn phải giữ:** 10 ms CPU mỗi request; D1 100.000 dòng ghi/ngày.
- **Khi nào trả gói Paid (5 USD/tháng):** có lỗi `exceededCpu`, hoặc p95 CPU của `/ask` > 8 ms (đề xuất của tôi), sau khi đã chuyển phần tính được sang lúc ingest.

## 5. Các thành phần theo giai đoạn

### GĐ1. Spike trên Cloudflare (làm trước, có gate)

Mục tiêu: thay các số [ƯT] quan trọng bằng số đo thật trước khi build.
- **S1. Latency từ một Worker** (p50/p95, n ≥ 50):
  - Workers AI bge-m3 embed 1 câu (ƯT 0,15 s);
  - Vectorize query topK 50;
  - D1 FTS5 query (ƯT 15–40 ms).
- **S2. Độ khớp vector:** cosine giữa bge-m3 Workers AI và bản Ollama (`data/index/bge-m3/vectors.npy`) trên 50 chunk. Ngưỡng ≥ 0,99. Nếu thấp hơn thì embed lại kho bằng Workers AI, khoảng 0,04 USD [ƯT] cho 3,37M ký tự.
- **S3. Độ trễ hiển thị của Vectorize:** từ lúc upsert tới lúc query thấy vector mới.
- **S4. Kiểm luna production trên OpenRouter.** Model đã chốt là `openai/gpt-6-luna` effort low. Không cần chọn lại, chỉ cần kiểm:
  - (a) Câu trả lời qua OpenRouter có tương đương câu trả lời qua codex không: so Perf trên 40 câu dev, chênh không quá 2SE.
  - (b) Đo thật chữ đầu tiên, toàn bộ thời gian sinh và USD/câu với **prompt 500 từ**. Ghi phân bố độ dài câu trả lời.
  - Mô hình độ trễ hiện tại `wall = 1,80 + 0,0737·in_k + 5,59·out_k` là [ƯT], fit trên model khác.
- **S5. Container Python:** cold start, và thời gian ingest 1 văn bản (ƯT 9 ms parse + embed).
- **S6. Jev gọi từ Worker:** đo p50/p95 độ trễ (local VN đo được 0,87/1,0 s), tỉ lệ lỗi, và kiểm hành vi timeout 3 s. Cần n ≥ 50 với state thật khoảng 1.400 token.
- **S7. Ghép đầu-cuối:** chạy pipeline S-J60 hoàn chỉnh từ Worker trên 40 câu dev. So p50/p95 thật với các số [ƯT]: p95 khoảng 5,0–5,9 s với giới hạn 60 từ.
- **Gate, quay lại sửa spec trước GĐ2 nếu gặp một trong các trường hợp sau:**
  - tổng p50 phần tất định (embed + Vectorize + D1) > 1 s;
  - S2 < 0,99 mà không sửa được;
  - p95 đầu-cuối > 10 s với prompt 500 từ. Khi đó hạ giới hạn từ hoặc tách câu trả lời.
- **Nếu Jev từ Worker có p95 > 2 s:** S-J60 không còn lợi về p95, nên tắt gate và chạy như K1. Không cần sửa spec.

**Kết quả đo 2026-12-03** (`spike/`, gói Free, 108 văn bản, 50 câu dev, gọi từ VN, LLM giả lập):

| Mục | Kết quả [ĐO] | Trạng thái |
|---|---|---|
| S1 | Phần tất định p50 440 ms, p95 745 ms (embed p50 169 ms; Vectorize + D1 song song 246 ms; ghép ngữ cảnh 35 ms) | Qua gate (≤ 1 s). Chưa tách riêng Vectorize và D1 |
| S2 | Cosine Workers AI so với Ollama, n = 60: min 0,9997 | Đạt, dùng lại vector cũ |
| CPU | `/full` p50 4, p95 6, max 7 ms; không có `exceededCpu`; log chỉ bắt được 28/50 request | Đạt có điều kiện: chưa gồm cổng từ chối, dẫn chiếu, chú thích, verify theo node, lượt 2, stream thật |
| S3, S4, S6, S7 | Chưa đo | S4, S6, S7 cần nạp OpenRouter |
| S5 | Không áp dụng ở chế độ demo | |

### GĐ2. Ingest (Python, Container)

- **Tải:** HTML trang văn bản Công báo (ưu tiên), docx/PDF nếu có. PDF scan dùng OCR (`02_ocr_evaluation.md`). Bản gốc lưu R2 `raw/{source}/{source_id}`.
- **Parse:** cây Văn bản > [Phần] > [Chương] > [Mục] > Điều > Khoản > Điểm. Gồm văn bản kèm theo (Điều trùng số, xem `01` §3), phụ lục, dòng bảng (kèm dòng tiêu đề, STT), chú thích VBHN `[n]`, và văn xuôi không có Điều (TB/CĐ/CT/KH). Chuẩn hóa NFC, NBSP, ký tự Cyrillic lẫn vào số hiệu. Lưu cây JSON vào R2 `trees/{doc_id}/{content_hash}.json`.
- **Chunk:** mỗi Điều là một chunk. Điều dài được cắt tại **ranh giới Khoản sau khi cửa sổ đã vượt 1.500 ký tự**, nên chunk có thể dài hơn 1.500; khi embed cắt ở 6.000 ký tự (đúng `exp1_bm25.parse_doc` và `HWorld().texts`). Văn bản ngắn cũng được chunk như mọi văn bản. **Slice** là một Khoản, một dòng bảng, hoặc một chú thích (`make_slices`).
- **Embed:** bge-m3 (Workers AI `@cf/baai/bge-m3`), 1.024 chiều, chuẩn hóa. Dòng bảng **không embed**, vì FTS slice đã bắt được (`F_round2` §2.4).
- **Gate chất lượng parser:** các cờ sanity (`F_round2` §2.2). Văn bản bị cờ **vẫn tìm được**, nhưng mang nhãn "chưa kiểm cấu trúc" trên thẻ trích dẫn và trang văn bản. Lý do: không có người duyệt, nên chặn thì văn bản sẽ bị chặn mãi. Admin xem danh sách cờ để sửa parser.
- **Idempotent:** khóa là số hiệu chuẩn hóa cộng `content_hash`. Trùng hash thì bỏ qua. Hash đổi (đính chính) thì tạo phiên bản mới.
- **Bootstrap:** 108 văn bản hiện có đi qua đúng pipeline này. Có thể nạp sẵn `data/index/bge-m3/` nếu S2 đạt.
- Sửa race ghi cache khi chạy song song (lỗi `qemb_06b.npz` ở debate 4). Áp dụng cho mọi cache file và KV.

### GĐ3. Query Worker (TypeScript)

Port nguyên logic M2-A-final với cấu hình `experiments/H/runs/FROZEN_d4.json` → `M2-A-final`:

| Tham số | Giá trị | Ý nghĩa |
|---|---|---|
| `S1_HARD` | 0,40 | s1 dưới ngưỡng này thì từ chối |
| `S1_LOW` | 0,57 | vùng thấp: bật kiểm neo/tỉnh |
| `TOP1` / `TOPN` | 5 / 1 | số Điều của văn bản đầu / mỗi văn bản phụ |
| `NDOC` | 3 | số văn bản tối đa (+ văn bản liên kết theo số hiệu) |
| `HEADER_CAP` / `SPECIAL_CAP` | 800 / 1.500 ký tự | header văn bản / Điều ban hành-hiệu lực |
| `PICK_SL`, `SL_NB`, `SLICE_CAP` | 2, 0, 1.500 | slice mỗi văn bản, không lấy slice kề |
| `UNIT_CAP` | 6.000 ký tự | độ dài tối đa của mỗi Điều trong ngữ cảnh |
| `SHORT`/`SHORT2` | 12.000 ký tự | văn bản ngắn hơn mức này thì đọc nguyên văn |
| `UNITS` | dense | xếp Điều bằng dense; BM25 chỉ dùng để trộn ở cấp văn bản |
| `VERIFY` | v3 | nhãn lấy từ node chứa quote, so không phân biệt hoa/thường |

Ngưỡng s1 ban đầu được chỉnh cho qwen3-0.6b. Debate 5–7 dùng nguyên các ngưỡng này với bge-m3 và đã chấm mù trên holdout5–7. Kết quả: cổng s1 không chặn nhầm câu nào trên dev6 [ĐO, debate6/C_round1]. **Giữ nguyên ngưỡng**, không hiệu chỉnh lại.

**Tham số bổ sung từ debate 5–6.** Runner tham chiếu là `experiments/D6/final/final_core.py`, `CONFIGS["S-J60"]`, `FROZEN_d6.json`.

| Tham số | Giá trị | Ý nghĩa |
|---|---|---|
| `GEN_MODEL` / `GEN_EFFORT` | `openai/gpt-6-luna` / low | model sinh, dùng cho cả hai lượt |
| `PROMPT` | v2, **giới hạn answer 500 từ** | người dùng chốt 2026-12-02 (bản đã chấm dùng 60 từ) |
| `P2` | giữ câu trả lời `insufficient` nếu có ≥ 2 trích dẫn đã kiểm | trả lời phần có căn cứ |
| `R` (lượt 2) | `TOP1` 20, `TOPN` 5, cộng mở rộng theo từng vế câu hỏi ≤ 9.000 ký tự, không trần token | chạy khi lượt 1 báo `insufficient` hoặc không có quote nào kiểm được |
| `JEV` | `typesafe/jev-1.14`; khóa `miss_en`/`suff_en`/`cov_en`; state = câu hỏi + nhãn + 160 ký tự đầu mỗi khối (tối đa 12 khối); τ = 0,6; bắt đầu t = 0,2 s; timeout 3 s | nếu `miss_en` ≥ τ và prompt lượt 2 khác prompt lượt 1 thì bắt đầu lượt 2 ngay |

**Luồng xử lý:**
1. **Câu có số hiệu:** regex tra D1, giới hạn tìm trong văn bản đó. Cổng s1 vẫn áp dụng.
2. **Tìm song song:**
   - embed (Workers AI, timeout 1 s) → Vectorize top-50;
   - FTS5 trên chunk. Lưu ý: BM25 đã đo dùng thêm cặp âm tiết liền nhau, tokenizer `unicode61` của FTS5 không có. Phải đo lại độ đủ ngữ cảnh trước khi chốt (plan, M2).

   Nếu embed timeout: chạy chỉ với FTS và hạ một mức tin cậy.
3. **Chọn văn bản:** RRF giữa hạng dense-max và BM25-max ở cấp văn bản. **Chọn Điều:** theo dense.
4. **Slice:** FTS5 slice trong các văn bản đã chọn, lấy 2 slice cho mỗi văn bản **không được đọc nguyên văn**.
5. **Ghép ngữ cảnh:** văn bản ≤ 12.000 ký tự đọc nguyên văn. Văn bản dài hơn lấy header, Điều ban hành/hiệu lực, top Điều, Điều dẫn chiếu, chú thích VBHN, slice. Văn bản sửa đổi thêm khối danh sách thao tác sửa đổi/bổ sung/bãi bỏ (≤ 4.000 ký tự).
   - **Không có trần token tổng.** Bản đã đo không cài trần; chỉ có trần từng khối. (Ngưỡng 12.000 ở trên là **ký tự** của một văn bản.)
   - Token trung bình mục tiêu khoảng 6–8k [ĐO 09: bge-m3 7,7k trên holdout3].
6. **Cổng từ chối tất định:**
   - s1 < `S1_HARD` → từ chối, kể cả câu có nêu số hiệu (đúng hàm `gate` đã đo);
   - lệch tỉnh → từ chối;
   - vùng thấp và thiếu neo → từ chối.

   Khi từ chối, trả về danh sách văn bản gần nhất.
7. **Lượt 1, chạy hai việc song song:**
   - **(a) Gọi luna (stream).** Prompt v2: answer **≤ 500 từ**, quote 5–25 từ, và mọi Điều được dùng phải có claim (I3). LLM trả JSON `{answer, claims[{block, quote}], insufficient}`.
   - **(b) Gọi Jev.** Bắt đầu ở t = 0,2 s. Nếu `miss_en` ≥ 0,6 thì **bắt đầu lượt 2 ngay** (bước 9), không chờ lượt 1 xong.
   - Jev lỗi, refusal hoặc quá 3 s: coi như không gắn cờ, chạy tiếp như K1.
   - Prompt lượt 2 chỉ phụ thuộc vào câu hỏi, nên chạy sớm hay muộn thì câu trả lời vẫn như nhau.
8. **Verify v3 cho lượt 1:**
   - Quote phải nằm trong khối được trích: so từng đoạn, theo thứ tự, không phân biệt hoa/thường.
   - Nhãn và Khoản/STT lấy từ node của cây.
   - Claim sai bị loại.
9. **Quyết định (R + P2):**
   - Nếu lượt 1 có `insufficient` hoặc không còn quote nào kiểm được, thì chạy **lượt 2**. Lượt 2 dùng ngữ cảnh rộng hơn: K20 cộng mở rộng theo từng vế câu hỏi. Dùng kết quả lượt 2, trừ khi lượt 2 không đạt P2 mà lượt 1 đạt.
     - Nếu Jev đã khởi động lượt 2 sớm thì dùng kết quả đó.
     - Nếu chưa thì chạy lượt 2 lúc này. Trong lúc chờ, UI hiện "đang tìm thêm căn cứ…".
   - **P2:** câu trả lời bị gắn `insufficient` nhưng có ≥ 2 trích dẫn đã kiểm thì vẫn hiện, kèm ghi chú phần chưa đủ căn cứ. Ngược lại thì từ chối.
   - Lượt 2 thay cho cơ chế "retry 1 lần" của bản spec đầu.
   - **Hiển thị (người dùng chọn phương án (b), 2026-12-03):**
     - **Câu Jev gắn cờ:** **không stream lượt 1**. UI hiện "đang tìm thêm căn cứ…", và câu trả lời cuối hiện khi đã chọn xong giữa lượt 1 và lượt 2.
       - Jev cờ đúng: câu trả lời lượt 2 hiện khi lượt 2 xong.
       - Jev cờ nhầm (lượt 1 vẫn dùng được): câu trả lời lượt 1 hiện khi lượt 1 xong.
       - Jev trả về khoảng 1,1 s, sớm hơn chữ đầu tiên của lượt 1 (khoảng 2,6 s), nên luôn kịp quyết định trước khi stream.
     - **Câu không gắn cờ:** stream lượt 1 bình thường. Nếu sau đó R vẫn chọn lượt 2 (Jev bỏ sót, khoảng 2/11 câu cần lượt 2), UI xóa chữ đã hiện, hiện "đang tìm thêm căn cứ…", rồi hiện câu trả lời lượt 2.
10. **Kết quả:**
   - `cited_refs`: trích dẫn chính.
   - `support_refs`: căn cứ phụ, gồm Điều hiệu lực/ban hành không do LLM chọn.
   - Cảnh báo hiệu lực (GĐ4).

**Port phải giữ đúng hành vi đã đo.** Test vector sinh từ `experiments/D6/final` (S-J60) cho kết quả trùng `blocks` và `cited_refs` trên dev.
- Riêng prompt 500 từ là thay đổi chưa được chấm điểm. Đo ở S4/S7 (độ trễ) và ở GĐ7 trên holdout8 (Perf).

**Backlog sau v1** (có số đo, chưa sửa trong v1):
- Verify từ chối nhầm câu trả lời đúng (h3_ta_04, `08`).
- Nhãn trích dẫn phụ lục: J=1 nhưng A=0 (ta_01/02, `07`).
- Hai bug của bên A ở debate 4–5: Điều hiệu lực trong `special()`, và dẫn chiếu nội bộ "Điều N … này". Mỗi bug cần kèm test hồi quy.
- Hiện câu trả lời lượt 2 cho câu bị Jev gắn cờ: khoảng +0,1 Perf [ƯT], nhưng chữ đầu tiên chậm thêm 0,2 s (debate6/B_round2).

### GĐ4. Hiệu lực và quan hệ

- **Regex R1–R5** (strict, có `scope` whole/partial) theo `F_round2` §2.3, nguồn `experiments/C/exp7_relations.py`, `experiments/F/exp_f4_relations.py`. Precision: strict 29/30 trên mẫu mới; regex thô cũ khoảng 55% [ĐO, nhãn do agent gán].
- **Auto-verify (không có người duyệt):**
  - R1/R5 → `verified`;
  - R2/R3 → `verified` chỉ khi dòng có đúng 1 số hiệu và không có dấu hiệu "một phần";
  - còn lại → **1 lời gọi LLM/văn bản lúc ingest** (khoảng 0,0003–0,0005 USD [ƯT]). LLM trả `confirmed`/`rejected`/`unsure` kèm dòng nguồn. Cạnh `confirmed` được lưu là `llm_confirmed`, **không phải `verified`**. Mọi cạnh không `verified` chỉ hiện dưới dạng cảnh báo.
- **Cờ hiệu lực (không lưu nguyên văn cũ):** `doc_validity` và `node_validity` (`valid_from`, `valid_to`, `superseded_by`, `amended_by`). Truy vấn nhận `as_of`, mặc định hôm nay. Kết quả là trạng thái của văn bản/Điều tại ngày đó và cảnh báo nếu đã bị sửa hoặc thay thế. Nội dung trích vẫn là nguyên văn hiện có trong kho.
- **Văn bản ngoài kho:** `relations.obj_doc` có thể là số hiệu chưa có trong `documents`. Khi văn bản đó được RSS đưa về sau, ingest tự nối lại cạnh.
- **Hiển thị:** chỉ cạnh `verified` + `scope=whole` mới được ghi "hết hiệu lực". Cạnh partial hoặc chưa xác nhận chỉ hiện thành cảnh báo có dòng nguồn.
- **VBHN:** trích dẫn chính là `số VBHN › Điều › Khoản`. Văn bản gốc và văn bản sửa đổi (lấy từ chú thích `[n]` và khối "được sửa đổi bởi") được hiển thị dưới dạng căn cứ. Đây là quyết định của orchestrator ở debate 2.
- **Đối chiếu vbpl.vn:** xin API chính thức từ Cục CNTT Bộ Tư pháp. Không gọi `/api/` nội bộ của web (`03`). Trong v1 chỉ làm việc đối chiếu nếu có API (đề xuất của tôi).

### GĐ5. Phát hiện văn bản mới + thông báo

- **Cron Worker:** poll `https://congbao.chinhphu.vn/cac-van-ban-moi-ban-hanh.rss` mỗi 1 giờ trong giờ hành chính, mỗi 6 giờ ngoài giờ. Dùng `If-Modified-Since`/`If-None-Match`. UA ghi rõ tên bot, **không ghi email cá nhân**.
- **`source_docs`:** khóa là số hiệu + `source_id`. Item mới → Queue (1 message mỗi văn bản, retry backoff, DLQ, đồng thời 1–2, nghỉ 2–5 s giữa các request tới nguồn).
- **Sau khi ingest và relations xong:**
  - ghi `notifications`;
  - hiện trên trang "Văn bản mới" công khai, kèm các quan hệ `verified` mà văn bản mới chạm tới (ví dụ "sửa đổi Điều 5 của văn bản X").
- **Không gửi email, không có đăng ký nhận tin** (người dùng chốt 2026-12-03).
- **Giám sát:** cảnh báo khi RSS trả 0 item trong 48 giờ, hoặc lỗi liên tiếp.
- **Trước khi chạy thật:** kiểm `robots.txt` và điều khoản của congbao.chinhphu.vn (`03` ghi "chưa xác minh").

### GĐ6. Giao diện

- **Trang hỏi đáp:**
  - ô hỏi, kèm chọn ngày `as_of`;
  - câu trả lời stream;
  - thẻ trích dẫn (số hiệu › Điều › Khoản/STT), bấm vào mở nguyên văn và tô sáng đoạn quote;
  - nhóm "căn cứ phụ";
  - cảnh báo hiệu lực;
  - khi từ chối thì gợi ý văn bản gần nhất;
  - trạng thái **"đang tìm thêm căn cứ…"** khi lượt 2 đang chạy;
  - câu trả lời một phần (P2) ghi rõ vế nào chưa có căn cứ trong kho.
- **Trang văn bản:** cây mục lục, nguyên văn, quan hệ sửa đổi/thay thế, nguồn gốc (URL Công báo).
- **Văn bản mới:** trang "Văn bản mới" công khai, chung cho mọi người, có bộ lọc theo loại/cơ quan/lĩnh vực trên trang (không lưu).
- **Stack** (đề xuất của tôi): Worker phục vụ static assets cộng SSE. Framework UI nhẹ, chọn ở plan.
- **Định danh: không có đăng nhập.**
  - Hỏi đáp **không cần đăng nhập**. Có Cloudflare Turnstile và rate-limit theo IP (đề xuất của tôi).
  - `/admin/*` (danh sách cờ parser, quan hệ `llm_confirmed`/`unsure`, log) được bảo vệ bằng Cloudflare Access.
- **Chống lạm dụng và trần chi phí:**
  - rate-limit mỗi IP;
  - giới hạn độ dài câu hỏi;
  - **trần chi tiêu OpenRouter theo ngày**: vượt trần thì `/ask` trả "tạm hết hạn mức", không gọi LLM;
  - đặt giới hạn tín dụng trên OpenRouter.

### GĐ7. Chất lượng, cache, vận hành

- **Cache:**
  - Cache câu trả lời theo (câu hỏi chuẩn hóa, `as_of` theo ngày, phiên bản corpus và prompt). Invalidate theo `doc_id`/`node_id` bị chạm khi ingest.
  - Cache embedding câu hỏi trong KV.
  - **Không dùng semantic cache.**
- **Log mỗi request:** thời gian từng chặng, s1/vùng, văn bản đã chọn, token, kết quả verify, Jev (`miss_en`, độ trễ, lỗi), có chạy lượt 2 không và lượt 2 bắt đầu lúc nào, lý do từ chối, USD (gồm Jev).
- **CI:**
  - **Mỗi PR, không gọi LLM:** test parser (golden), độ đủ ngữ cảnh trên dev (`experiments/H2/ctxsuff.py` port), test vector TS khớp Python, sanity relations. **Chặn merge nếu độ đủ ngữ cảnh giảm ≥1 câu.**
  - **Mỗi release:** chạy LLM trên bộ đề mù, theo rubric 06 + R1–R4. Runner là `experiments/D6/final` hoặc bản port của nó. **Chạy tay trên máy dev** (đề xuất của tôi).
    - Judge giữ `gpt-6.1-sol` qua `codex exec`.
    - Phần sinh câu trả lời trong eval release dùng luna qua **OpenRouter**, tức đúng đường production. Codex chỉ dùng khi S4 xác nhận hai đường tương đương.
- **Bộ đề mù mới holdout8, ≥150 câu, không có người rà:**
  - 2 agent độc lập, không xem pipeline, mỗi agent viết một nửa;
  - mỗi agent chéo-kiểm `ground_truth` và Khoản/Điểm của nửa kia, đối chiếu nguyên văn bằng script verify (khuôn `scripts/eval/verify_holdout7.py`);
  - câu hai bên không thống nhất thì loại khỏi bộ;
  - **luật mới: `ground_truth` chỉ chứa ý mà câu hỏi thật sự hỏi.** Thông tin bổ sung để ở trường `extra` và judge không chấm phần đó. Lý do: phân tích holdout5–7 cho thấy đáp án chuẩn thường chứa thêm ý ngoài câu hỏi, làm điểm J bị thấp.

  Các bộ holdout đến holdout7 đã dùng hết.
- **Mốc so sánh "base" cho báo cáo/CV = RAG thường** (người dùng chốt 2026-12-03). Base không phải M2-A-final.
  - **Định nghĩa** (đề xuất của tôi):
    - embed câu hỏi bằng bge-m3;
    - lấy top-8 chunk từ Vectorize, chỉ dense;
    - gọi luna một lần với prompt "trả lời dựa trên ngữ cảnh, ghi nguồn [số hiệu, Điều]".
  - **Không có:** BM25/FTS, RRF, chọn văn bản, slice, header, Điều hiệu lực, cổng s1, verify, P2, R, Jev.
  - Số chunk K = 8 để lượng ngữ cảnh gần bằng final (khoảng 6–8k token), nhờ vậy so sánh công bằng.
  - **Cách chạy:**
    - Chất lượng: chạy bằng runner Python trên holdout8 cùng lúc với final.
    - Độ trễ và chi phí thật: Worker có cờ `mode=naive|final`, đo trên Cloudflare. Không deploy base cho người dùng.
  - **Bảng báo cáo cuối:** RAG thường → M2-A-final → S-J60, trên cùng holdout8. Mỗi dòng có Perf, từ chối nhầm, câu không có đáp án bị trả lời, p50/p95 thật, USD thật.
- **Việc đầu tiên trên holdout8:** chấm S-J60 với prompt 500 từ so với cùng cấu hình dùng prompt 60 từ. Nếu 500 từ làm Perf giảm quá 1SE, hoặc p95 vượt 10 s, thì quay về 60 từ hoặc chọn mức giữa.
- **Deploy:** wrangler, secrets (`OPENROUTER_API_KEY`), giới hạn chi tiêu OpenRouter, rate-limit mỗi người dùng.

## 6. Mô hình dữ liệu (D1)

```sql
documents(doc_id PK, so_hieu UNIQUE, loai, co_quan, tinh, ngay_ban_hanh, ngay_hieu_luc, trich_yeu,
          status, source, source_id, source_url, content_hash, tree_r2_key, created_at, updated_at)
nodes(node_id PK, doc_id FK, kind, path, article, clause, appendix, row, section, cite_article,
      parent_id, ord, text, chars)
chunks(chunk_id PK, doc_id, node_id, ord, text)      -- 1 dòng = 1 vector trong Vectorize (id = chunk_id)
slices(slice_id PK, doc_id, node_id, j, text)
chunks_fts, slices_fts                               -- FTS5, đồng bộ bằng trigger
links(src_node, dst_node, kind)                      -- dẫn chiếu nội văn bản
relations(rel_id PK, subj_doc, type, obj_so_hieu, obj_doc NULL, obj_node, scope, rule, source_line,
          status /* verified | llm_confirmed | unsure | rejected */, created_at)  -- obj_doc NULL = văn bản ngoài kho
doc_validity(doc_id, valid_from, valid_to, superseded_by, amended_by_json)
node_validity(node_id, valid_from, valid_to, amended_by_json)                 -- chỉ cờ, không lưu nguyên văn cũ
parser_flags(doc_id, flag, detail)                                           -- hiện nhãn "chưa kiểm cấu trúc"
source_docs(source, source_id, so_hieu, url, title, first_seen, content_hash, status)
notifications(id, doc_id, kind, created_at)  -- feed công khai
answer_cache(key PK, answer_json, doc_ids, node_ids, created_at)
spend_daily(day PK, usd)                                                     -- trần chi tiêu OpenRouter
ingest_log(id, doc_id, stage, ms, status, error, created_at)
```

**Metadata của Vectorize:** `doc_id`, `node_id`, `status`, `tinh`, `loai`.

## 7. Hợp đồng API

- **`POST /ask`** `{q, as_of?}` → SSE gồm các sự kiện:
  - `token` (chữ trả lời);
  - `citations` (`cited_refs` + `support_refs`, đã kiểm);
  - `warnings` (hiệu lực);
  - `done` (`{refused, reason, timings}`).
- **`GET /doc/:so_hieu`** → cây, nguyên văn, quan hệ, nguồn gốc. Có `?node=` để nhảy tới Điều cần xem.
- **`GET /notifications`** (feed công khai) `?loai=&co_quan=&linh_vuc=`. Không có API đăng ký.
- **Nội bộ:** `POST /ingest` (Queue consumer → Container). `/admin/*` (sau Cloudflare Access): cờ parser, quan hệ chưa `verified`, log, chi tiêu.

**Định dạng citation:**
```json
{"doc_number", "article", "clause", "appendix", "row", "section", "path", "quote", "node_id"}
```
Ví dụ phụ lục: `số hiệu › Phụ lục I › STT 4`, với `article` = Điều ban hành.

## 8. Tiêu chí nghiệm thu v1

| Tiêu chí | Ngưỡng | Đo bằng |
|---|---|---|
| Chất lượng | Perf ≥ 8,5 **và** không thấp hơn mốc S-J60 trong research (chạy lại trên holdout8 bằng runner Python) quá 2SE | Rubric 06 + R1–R4, holdout8 ≥150 câu (2 agent chéo-kiểm), ≥2 mẫu, judge sol chạy tay trên máy dev. Mốc tham khảo: holdout5–7 có Perf 8,73 / 8,75 / 9,07 [ĐO] |
| Trích dẫn | 0 nhãn do LLM tự viết; 100% quote khớp nguyên văn | test verify + log |
| Từ chối câu không có đáp án | ≥ 90%; từ chối nhầm câu có đáp án ≤ 5% | bộ đề mù |
| Độ trễ | Thẻ trích dẫn đã kiểm hiện ở p50 ≤ 5 s, p95 ≤ 10 s; chữ đầu tiên ở p50 ≤ **3,0 s** (người dùng nới từ 2,5 s ngày 2026-12-03; ước tính hiện tại khoảng 2,6 s [ƯT]). Câu bị Jev gắn cờ không stream, nên không tính vào "chữ đầu tiên"; với các câu đó chỉ tính thời gian toàn câu | log từ Worker thật |
| Chi phí | ≤ **0,005** USD/câu trung bình, gồm LLM + Jev + embedding (người dùng chốt 2026-12-02) | log token × giá, cộng `usage.cost` của Jev |
| Ingest | 1 văn bản mới searchable ≤ 15 phút sau khi RSS có; không rebuild | `ingest_log` |
| Hiệu lực | Precision của cạnh `verified` ≥ 95% trên mẫu ≥ 50 cạnh, trước khi bật hiển thị "hết hiệu lực" | Không có người duyệt: 2 agent độc lập gán nhãn mẫu và đối chiếu nguyên văn; chỉ tính các cạnh hai agent thống nhất |
| Bảo vệ public | Vượt rate-limit trả 429; chạm trần chi tiêu ngày thì không gọi LLM nữa; `/admin` không vào được khi chưa qua Access | test tích hợp |

## 9. Rủi ro

| Rủi ro | Giảm thiểu |
|---|---|
| Latency Workers AI/Vectorize/D1 khác ước tính | Spike GĐ1 có gate |
| Vector bge-m3 trên Workers AI khác bản Ollama | S2; embed lại kho bằng Workers AI (khoảng 0,04 USD) |
| Ngưỡng s1 không hợp bge-m3 | Hiệu chỉnh trên dev, đóng băng trước khi chấm bộ đề mù |
| Port Python → TS lệch logic | Test vector: cùng câu hỏi, so `blocks` và `cited_refs` |
| Luna qua OpenRouter khác luna qua codex | S4(a) so Perf trên 40 câu dev; eval release dùng đường OpenRouter |
| Jev: API còn alpha, không tất định (±0,03), ngưỡng gắn với phiên bản | Ghim `jev-1.14`; timeout 3 s rồi chạy như K1; Jev chỉ ảnh hưởng thời điểm, không ảnh hưởng nội dung câu trả lời; log tỉ lệ lỗi; S6 đo độ trễ từ Worker |
| Prompt 500 từ làm câu trả lời dài: p95 tăng, judge trừ điểm "thông tin thừa" | Đo ở S4/S7 và holdout8 (§5 GĐ7); có đường lùi về 60 từ |
| Số dư OpenRouter (hiện khoảng 0,04 USD) | Nạp tiền trước GĐ1; giới hạn tín dụng cùng trần chi tiêu theo ngày |
| RSS đổi định dạng hoặc Công báo đăng trễ | Giám sát 0 item; lưu cả ngày ban hành và ngày đăng |
| Quan hệ sai (không có người duyệt) | Chỉ `verified` (luật tất định có precision đo bằng chéo-kiểm agent) mới được kết luận; `llm_confirmed`/`unsure` chỉ cảnh báo |
| Cảnh báo hiệu lực thưa vì kho nhỏ | Hiển thị "văn bản X (chưa có trong kho)"; cạnh tự nối lại khi RSS đưa văn bản đó về |
| Public bị lạm dụng hoặc đốt chi phí | Turnstile, rate-limit, trần chi tiêu ngày, giới hạn tín dụng OpenRouter |
| Overfit bộ eval | Bộ đề mù mới; không tune trên đó; protocol so cặp ≥2 mẫu |

## 10. Quyết định tôi tự chốt (người dùng nên soát)

1. ~~Trần ngữ cảnh khoảng 12k token~~ Đã bỏ ngày 2026-12-03 vì bản đã đo không có trần.
2. Ngưỡng độ trễ ở §8. Trần chi phí 0,005 USD do người dùng chốt.
3. Bỏ "retry 1 lần khi verify thất bại", vì lượt 2 (R) đã thay thế.
4. Không có đăng nhập, không có email (người dùng chốt). Hỏi đáp dùng Turnstile + rate-limit.
5. Không đối chiếu vbpl.vn trong v1 nếu chưa có API chính thức.
6. Dòng bảng không embed, chỉ đưa vào FTS.
7. UA của bot không chứa email cá nhân.
8. Văn bản bị cờ parser vẫn tìm được, kèm nhãn "chưa kiểm cấu trúc".
9. Cạnh LLM xác nhận được lưu là `llm_confirmed` và chỉ hiện dạng cảnh báo, không bao giờ thành "hết hiệu lực".
10. Eval release chạy tay trên máy dev. Judge giữ `gpt-6.1-sol`. Phần sinh câu trả lời dùng luna qua OpenRouter.
11. (Người dùng đã chọn 2026-12-03) Câu bị Jev gắn cờ không stream lượt 1, mà hiện "đang tìm thêm căn cứ…" (§5 GĐ3 bước 9).
12. Khi Jev ở Worker có p95 > 2 s thì tắt gate. Tắt gate không cần sửa spec.

**Nguồn các quyết định do người dùng chọn:**
- **2026-11-30:** v1 đủ 7 giai đoạn; ingest Python + query TS; `as_of` chỉ gắn cờ; kho 108 văn bản + RSS; public; không có người duyệt tay.
- **2026-12-01:** không có đăng nhập.
- **2026-12-03:** không có đăng ký email; chọn hiển thị (b) cho câu bị Jev gắn cờ; nới chữ đầu tiên lên 3,0 s.
- **2026-12-02:**
  - thứ tự ưu tiên Perf > tốc độ > chi phí, trần 0,005 USD/câu;
  - dùng Jev, cấu hình v1 = S-J60;
  - giới hạn câu trả lời 500 từ.

## 11. Để lại cho người build

- Chọn framework UI và thư viện SSE.
- Định dạng test vector giữa Python và TS. Đề xuất: JSONL gồm `{question, qv_sha, sel, blocks[(ref, sha1(text))], cited_refs}` sinh từ `h_core.py`.
- Chọn thư viện OCR theo `02_ocr_evaluation.md`.
- Tên bảng và cột chi tiết, migration D1.
- Lịch Cron cụ thể.
- Ngưỡng rate-limit và trần chi tiêu ngày cụ thể (bắt đầu thấp, chỉnh theo log).
- **Đề xuất để sau (người dùng dặn lưu lại 2026-12-03): chọn khu vực máy chủ** để giảm độ trễ, sau khi có số đo ở spike. Các hướng có thể thử:
  - provider routing của OpenRouter (ưu tiên provider có độ trễ thấp hoặc gần châu Á);
  - Smart Placement của Cloudflare Worker;
  - vị trí của D1 và Vectorize.

## 12. Thay đổi so với bản 2026-11-30

| Mục | Bản cũ | Bản này | Căn cứ |
|---|---|---|---|
| Đường query | M2-A-final, có retry 1 lần | **S-J60** = M2-A-final + P2 + R + gate Jev song song | Báo cáo 11, 12; PREREG_holdout5/6/7 |
| Model sinh | Chọn ở spike S4 (mốc flash-lite) | `openai/gpt-6-luna` low. Terra và 6.2-sol đã thử và bị loại | Báo cáo 13; RESULTS_LOG |
| Prompt | v2, answer ≤ 60 từ | v2, answer **≤ 500 từ** (người dùng chốt, chưa đo) | Phân tích mất điểm holdout5–7 |
| Trần chi phí | 0,003 USD/câu | **0,005** USD/câu, gồm Jev | Người dùng chốt 2026-12-02 |
| Ngưỡng s1 | Phải hiệu chỉnh lại cho bge-m3 | Giữ nguyên, vì đã chấm mù với bge-m3 | debate 5–7 |
| Spike | S1–S5 | Thêm S6 (Jev từ Worker), S7 (đầu-cuối). S4 đổi thành bước kiểm luna | §5 GĐ1 |
| Bộ đề | ≥150 câu mới | holdout8, ground_truth chỉ chứa ý được hỏi | §5 GĐ7 |
| Nghiệm thu chất lượng | Total ≥ 8,0 | Perf ≥ 8,5 và không kém mốc S-J60 quá 2SE | §8 |
| Đăng nhập | Đã bỏ (2026-12-01) | Giữ nguyên | – |
| Email | Double opt-in, digest | **Bỏ hẳn**: chỉ có trang "Văn bản mới" công khai | Người dùng chốt 2026-12-03 |
| Chữ đầu tiên p50 | ≤ 2,5 s | ≤ 3,0 s | Người dùng chốt 2026-12-03 |

## 13. Thay đổi ngày 2026-12-03 (lần 3)

| Mục | Trước | Sau | Căn cứ |
|---|---|---|---|
| Slice | 2 slice cho mỗi văn bản đã chọn | Chỉ văn bản không đọc nguyên văn | `h_core.assemble` |
| Cổng s1 với câu có số hiệu | Không từ chối chỉ vì s1 thấp | Vẫn từ chối khi s1 < 0,40 | `g_pipeline.gate` |
| Trần ngữ cảnh 12k token | Có | Bỏ | Không có trong code đã đo |
| Độ dài chunk | ≤ 1.500 ký tự | Cắt ở ranh giới Khoản sau 1.500 ký tự | `exp1_bm25.parse_doc` |
| Khối thao tác sửa đổi | Không nêu | Nêu ở bước 5 | `h_core.assemble` |
| Lượt 2 | Luôn dùng lượt 2 | Giữ lượt 1 nếu lượt 2 không đạt P2 mà lượt 1 đạt | `final_core.run_set` |
| Hạ tầng bản đầu | Paid, Containers | Chế độ demo gói Free (§4b) | Người dùng chọn |
| Spike | Chưa đo | S1, S2, CPU đã đo | `spike/`, RESULTS_LOG |

