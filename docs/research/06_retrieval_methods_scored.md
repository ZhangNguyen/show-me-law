# 06. Ba phương pháp retrieval ứng viên, rubric /10 và chấm điểm

Ngày: 2026-11-29. Không đọc `C:\AI\RAG`, không đọc `04_method_debate.md`. Code: `C:\LegalRAG\experiments\H\`.
Ký hiệu: **[ĐO]** chạy thật trên máy dev; **[ƯT]** ước tính (ghi rõ công thức/nguồn).

> Mục 1–2 (phương pháp + rubric) được viết và lưu **trước khi chạy bất kỳ phép đo nào** của báo cáo này (đăng ký trước).

## 1. Ba phương pháp ứng viên (đăng ký trước)

Chung cho cả ba (đã hội tụ ở 05/F/G, không tranh luận lại):
- Parser cây của F (`vendor/f_tree.py`): Điều / văn bản kèm theo / phụ lục / dòng bảng / chú thích VBHN; nhãn trích dẫn do node sinh (VBHN trích chính VBHN, phụ lục → Điều ban hành + appendix/row, văn bản không có Điều → article "" + section).
- Regex số hiệu → lọc thẳng văn bản.
- **Embedding: `qwen3-embedding-0.6b`** (có trên Workers AI `@cf/qwen/qwen3-embedding-0.6b`), chạy local qua Ollama để thí nghiệm. Lý do: (a) G5 đo P5 92/95 so với 93/95 của qwen3-8b; (b) bỏ được p95 27 s của OpenRouter; (c) thí nghiệm này không được dùng credit OpenRouter nên holdout không thể nhúng bằng 8b. Đây cũng là câu trả lời cho tranh chấp "embedding OpenRouter vs Workers AI" của debate 2.
- 1 lời gọi LLM sinh: JSON `{answer, claims[{block, clause, quote}], insufficient}`; kiểm quote nguyên văn trong khối; nhãn lấy từ khối; claim sai bị loại; không còn claim/`insufficient` → từ chối. Điều hiệu lực để ở `support_refs`, không tính vào `cited_refs`.
- Cổng từ chối tất định của G/F (s1 cứng, lệch tỉnh, neo khi s1 thấp). Vì 0.6b cho s1 thấp hơn 8b khoảng 0,05 (G5 [ĐO]), ngưỡng khởi điểm = ngưỡng G − 0,05: `S1_HARD 0,40`, `S1_LOW 0,57`.

### M1. "P5-dense": kiến trúc hội tụ, không router
Dense cấp chunk Điều (cửa sổ ≤1500 ký tự) → chọn văn bản (điểm ≥ s1 − 0,04, tối đa 3, + văn bản liên kết theo số hiệu, tổng ≤4) → ngữ cảnh P5 của F + chỉnh của G: header, Điều ban hành/hiệu lực, top-5 Điều cho văn bản đầu, top-2 cho văn bản khác, Điều dẫn chiếu, chú thích VBHN, thao tác sửa đổi, BM25 cấp node trong văn bản (2 node), văn bản ngắn (≤12k ký tự) đọc nguyên văn. Đây là `experiments/G/pipeline_final.py` thay index dense bằng 0.6b. Trả lời luôn hai tranh chấp còn lại của debate 2: **không router LLM**, **văn bản đầu lấy top-5**.

### M2. "Hybrid đa tầng" (FTS5 + dense, slice → scale-up)
Lấy cảm hứng từ MacRAG (truy hồi ở mức "slice" mịn rồi mở rộng lên chunk cha/văn bản, arXiv 2505.06569) và hybrid BM25 + dense trên kho luật VN có tiêu đề Luật/Chương/Điều gắn vào chunk (DRiLL, VLSP 2025):
1. Tầng chunk: RRF(BM25/FTS5, dense) trên cùng các chunk Điều → xếp hạng đơn vị Điều và văn bản (điểm văn bản = RRF của hạng văn bản theo BM25-max và dense-max). Lý do: 0.6b yếu hơn 8b (recall@5 0,923 vs 0,961 [ĐO-G5]); FTS5 là miễn phí trên D1 và là đường dự phòng khi embed timeout.
2. Tầng slice: trong các văn bản đã chọn, BM25 trên **slice** = một Khoản / một dòng bảng (kèm dòng tiêu đề bảng và nhãn node) / một chú thích. Slice trúng được **scale-up**: nhãn node + slice + slice kề trước/sau, thay vì `node.text[:2500]` như P5 (P5 cắt cụt phụ lục dài).
3. Phần còn lại giống M1 (header, Điều hiệu lực, dẫn chiếu, thao tác sửa đổi, cổng, 1 lời gọi sinh). Cổng s1 vẫn dùng dense-max.

### M3. "Router LLM 2 tầng" (đọc có định hướng)
Theo hướng D (debate 1) và các hệ thống 2 tầng lọc lexical-semantic rồi LLM phân tích (NOWJ@COLIEE 2025, arXiv 2509.08025; duyệt cây điều khoản bằng LLM, LegalReasoner arXiv 2506.07443):
1. Tầng 1 (tất định): RRF(BM25, dense) cấp văn bản → **top-12 thẻ danh mục** (số hiệu, loại + trích yếu, cơ quan, 2 đoạn trúng tốt nhất ≤200 ký tự).
2. Tầng 2 (LLM gọi #1): chọn ≤3 văn bản cần đọc, hoặc `none` (→ từ chối). Không tự định tuyến khi câu hỏi nêu số hiệu có trong kho.
3. Tầng 3: ngữ cảnh kiểu P5 nhưng **chỉ trong văn bản router chọn**, đơn vị Điều xếp lại bằng dense trong phạm vi văn bản đó.
4. LLM gọi #2: sinh + kiểm như M1. Cổng tất định chỉ giữ lệch tỉnh và s1 cứng; vùng thấp do router quyết.
Đây là phép đo trực tiếp tranh chấp "router LLM" của debate 2 (G: không router; F: router ở vùng thấp).

## 2. Rubric /10 (đăng ký trước)

`Tổng = 0,50 × Perf + 0,25 × Cost + 0,25 × Time`, mỗi thành phần thang 0–10. Chấm riêng trên **dev** (v2 68 + complex 31 = 99 câu, 4 câu không có đáp án) và **holdout** (`holdout_blind.jsonl`, 34 câu, 4 câu không có đáp án). Không tune trên holdout.

### 2.1 Performance (50%)
`Perf = 10 × (0,25·A + 0,15·B + 0,10·R + 0,15·U + 0,35·J)`, mọi đại lượng ∈ [0,1], tính bằng `scripts/eval/score.py` (macro trên câu có đáp án, nhóm ALL) và judge:
- **A** = `cite_doc_art_cov`: tỉ lệ ref gold (văn bản + Điều) được trích.
- **B** = `cite_doc_art_cl_cov`: như trên, thêm Khoản (gold không ghi Khoản thì không đòi).
- **R** = `recall@10_doc_art` của `retrieved_refs` (với M3: đơn vị trong văn bản router chọn, rồi khối ngữ cảnh).
- **U** = 0,5 × (tỉ lệ câu không có đáp án được từ chối, `abstain_no_cite`) + 0,5 × (1 − tỉ lệ câu có đáp án bị từ chối nhầm).
- **J** = điểm judge trung bình / 2 trên câu có đáp án. Judge LLM (gpt-6-luna) so `answer` với `ground_truth`: 2 = đúng và đủ ý chính; 1 = đúng một phần / thiếu ý quan trọng; 0 = sai, mâu thuẫn, hoặc từ chối. Câu bị từ chối = 0, không gọi judge.

### 2.2 Cost (25%) — USD/câu [ƯT]
`Cost = clamp(10 − 2·log2(c / 0,001), 0, 10) − phạt_ingest`. Tức 0,001 USD → 10; 0,002 → 8; 0,004 → 6; 0,008 → 4; 0,016 → 2; ≥0,032 → 0.
- `c` = Σ lời gọi LLM (token vào × 0,25 USD/M + token ra × 1,50 USD/M, giá `google/gemini-3.1-flash-lite` trên OpenRouter, mức Google AI Studio/Vertex chuẩn) + embed câu hỏi Workers AI (0,0118 USD/M token) + Vectorize (1024 chiều × 0,01 USD/M chiều truy vấn = 0,00001 USD/câu). Token = ký tự/3 (quy ước của 05/F/G). Token ra lấy từ độ dài output thật của luna /3.
- `phạt_ingest`: 0 nếu thêm văn bản là tăng dần và ≤0,001 USD/văn bản; 0,5 nếu ≤0,01 USD/văn bản; 2 nếu cần rebuild toàn cục hoặc >0,01 USD/văn bản.

### 2.3 Time (25%) — giây tới câu trả lời đã kiểm trích dẫn [ƯT trên phần ĐO]
`Time = clamp(12 − T*, 0, 10)`, `T* = 0,5·p50 + 0,5·p90` của `T` mỗi câu. Tức ≤2 s → 10; 4 s → 8; 6 s → 6; 8 s → 4; ≥12 s → 0.
- `T = t_det + t_embed + t_vec + Σ_lời gọi wall(in, out)`.
- `t_det` **[ĐO]**: thời gian ghép ngữ cảnh/retrieval Python trên máy dev (cộng BM25 trong bộ nhớ).
- `t_embed` = 0,15 s **[ƯT]** (Workers AI qua binding, tài liệu không công bố; G ước 50–200 ms). `t_vec` = 0,05 s **[ƯT]** Vectorize + D1/FTS5 (G đo FTS5 SQLite p50 15 ms).
- `wall(in, out) = 1,80 + 0,0737·in_k + 5,59·out_k` giây **[ƯT]**: mô hình khớp từ 128 lời gọi trả phí thật gemini-3.1-flash-lite (D vòng 3, `docs/research/debate/D_round3.md`, độ lệch chuẩn phần dư 0,76 s). Câu trả lời chỉ hiện trích dẫn sau khi kiểm, nên tính cả thời gian sinh, không chỉ TTFT; TTFT (= wall − 5,59·out_k) được ghi kèm để tham khảo.
- Latency của luna (~7–15 s/lệnh qua `codex exec`) **không** dùng cho điểm, vì không đại diện prod.

### 2.3b Sửa đổi rubric giữa chừng (ghi trước khi chấm judge lần nào)
Sau khi vòng 0 bằng 0.6b đã chạy (chưa chấm judge), orchestrator chuyển **embedding chính sang `qwen/qwen3-embedding-8b`** (corpus: cache `experiments/C/emb_qwen3_8b.npy`, cắt 1024 chiều; query qua OpenRouter). Rubric đổi đúng một chỗ:
- Run 8b: `t_embed` cộng vào p50/p90 = **p50 3,345 s / p95 8,017 s** đo thật từ máy dev tới OpenRouter (`experiments/C/exp8_latency.json`, n=68, 1 câu/lời gọi; dùng p95 thay p90 cho thận trọng); chi phí embed = 2,757e-5 USD/68 câu (đo). Ngưỡng cổng dùng của G cho 8b: `S1_HARD 0,45`, `S1_LOW 0,62`.
- Run 0.6b (tag `e06*`): giữ như §2.2–2.3 (Workers AI, 0,15 s [ƯT]). Đây là **phương án edge/đối chứng**.

**Hạn chế phát sinh [quan trọng]:** lời gọi OpenRouter để nhúng 34 câu holdout bằng 8b bị hệ thống quyền chặn (người dùng đã dặn không dùng credit OpenRouter; chỉ thị của orchestrator không được coi là sự đồng ý của người dùng). Cache sẵn có chỉ chứa 99 câu dev. Vì vậy **holdout chỉ chấm được với 0.6b**; 8b chỉ có số dev.

### 2.4 Quy tắc vòng cải tiến
Phương pháp nào có **Tổng dev < 8** được cải tiến tối đa 3 vòng. Mỗi thay đổi phải xuất phát từ lỗi quan sát trên **dev** và từ cấu trúc văn bản (data/raw), không từ câu holdout. Điểm holdout được tính mỗi vòng nhưng chỉ đọc **số tổng**, không đọc lỗi từng câu holdout cho tới vòng cuối.

## 3. Tự phản biện sau khi chốt phương pháp + rubric

- **Ba phương pháp không độc lập:** cả ba dùng chung parser, cổng và lời gọi sinh, chỉ khác tầng truy hồi/chọn văn bản. Đây là chủ ý (đo đúng phần "retrieval"), nhưng nghĩa là chênh lệch sẽ nhỏ và dễ nằm trong nhiễu (dev 95 câu có đáp án, holdout 30).
- **Cost và Time gần như hoàn toàn là [ƯT]:** giá token là giá niêm yết, token = ký tự/3, wall-clock từ mô hình khớp 128 lời gọi của debate 1 (ngoài vùng >23k token là ngoại suy). Chỉ `t_det` và độ dài output là đo thật. Thành phần Time vì vậy chủ yếu phản ánh **token vào/ra và số lời gọi LLM**, không phải latency thật trên Cloudflare.
- **Judge cùng họ model với bộ sinh** (luna chấm luna) → có thể thiên vị dễ dãi; luna mạnh hơn flash-lite nên J/A/B có thể **lạc quan** so với prod.
- **Ngưỡng cổng 0,40/0,57** suy từ độ lệch s1 G5 đo trên chính dev; holdout chưa từng thấy.
- **Rubric thưởng ít token:** M3 bị phạt cấu trúc vì 2 lời gọi; đây là ưu tiên "nhanh" của sản phẩm, không phải thiên vị ẩn.
- Recall@10 của M3 tính trên văn bản router đã chọn, nên nhạy với lỗi router; điều này là đúng bản chất, nhưng không so 1-1 với R của M1/M2.

## 4. Cách chạy và cái gì đo thật

- Dev = `legal_benchmark_v2` (68) + `legal_benchmark_complex` (31) = 99 câu (95 có đáp án, 4 không). Holdout = `holdout_blind` 34 câu (30 + 4).
- Mỗi câu 1 request riêng (không gộp). LLM sinh + router + judge = `gpt-6-luna` qua `codex exec`: 918 lời gọi, luna p50 9,4 s / p90 12,6 s. Con số này **không đại diện prod** và không dùng để tính điểm.
- 0 lời gọi OpenRouter trong cả phiên. Query embedding 8b của dev lấy từ cache có sẵn của G; holdout không nhúng được bằng 8b (§2.3b). Tổng chi 0 USD.
- **[ĐO]:**
  - A, B, R, U (score.py), J (judge luna), tỉ lệ từ chối;
  - token vào/ra (ký tự/3 của prompt và output thật);
  - `t_det` (Python, máy dev; chạy trong 4 luồng song song với lúc chờ codex nên có thể hơi cao);
  - latency embed 8b (số đo cũ của C).
- **[ƯT]:** USD/câu (giá niêm yết × token ước), wall-clock LLM (mô hình khớp của D vòng 3), latency Workers AI/Vectorize/D1.

## 5. Các vòng và thay đổi

| Vòng | Thay đổi | Áp cho | Lý do (lỗi dev quan sát) | LLM mới? |
|---|---|---|---|---|
| r0 | Như đăng ký §1 | M1, M2, M3 | — | có |
| r1 | **Nhãn trích dẫn lấy từ node cây chứa quote**, thay vì từ khối ngữ cảnh. Khoản = dòng "N." gần nhất trước quote trong Điều. Quote có "..." được kiểm từng đoạn theo thứ tự | cả ba | Văn bản ngắn đọc "toàn văn" và khối header cho `article=""`, nên LLM nhét "Điều 4" vào ô Khoản. 25/95 câu dev mất A dù trích đúng nội dung (vd nodoc_006–009, valid_001–009) | không (cache) |
| r2 | Parse JSON chịu được rác ở cuối (`raw_decode`). Quote chấp nhận "[...]" và danh sách nối bằng "; ". **M2: xếp hạng Điều chỉ bằng dense; BM25 chỉ dùng để hợp nhất cấp văn bản và chọn slice** | cả ba (+M2) | valid_026 (JSON thừa `"}`), nodoc_037 ("[...]"), nodoc_028. M2 r1 kéo sai Điều ở nodoc_004/025/035 | M1, M3: không; M2: có |
| r3 | **Embedding query chuyển sang edge** (`qwen3-embedding-0.6b` trên Workers AI, 0,15 s [ƯT]), giữ cấu hình r2 | cả ba | Với 8b qua OpenRouter, Time ≤2,6/10, nên Tổng tối đa khoảng 7,9 kể cả khi Perf = 10 (§6.3). Không thay đổi nào khác vượt được 8 | M1, M3: không; M2: có |

## 6. Bảng điểm

### 6.1 Dev, embedding 8b (OpenRouter), theo vòng

| Vòng | PP | A | B | R@10 | U (unans / từ chối nhầm) | J | **Perf** | USD/câu | **Cost** | T p50 / p90 (s) | **Time** | **Tổng** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| r0 | M1 | 0,699 | 0,692 | 0,981 | 1,00 / 0,063 | 0,863 | 8,24 | 0,00148 | 8,88 | 6,5 / 12,2 | 2,66 | **7,00** |
| r0 | M2 | 0,638 | 0,625 | 0,963 | 1,00 / 0,053 | 0,879 | 8,03 | 0,00220 | 7,73 | 6,8 / 12,6 | 2,32 | **6,53** |
| r0 | M3 | 0,692 | 0,685 | 0,992 | 1,00 / 0,074 | 0,853 | 8,18 | 0,00199 | 8,02 | 8,5 / 14,2 | 0,70 | **6,27** |
| r1 | M1 | 0,945 | 0,911 | 0,981 | 1,00 / 0,032 | 0,895 | 9,32 | 0,00148 | 8,88 | 6,6 / 12,2 | 2,60 | **7,53** |
| r1 | M2 | 0,908 | 0,871 | 0,963 | 1,00 / 0,042 | 0,895 | 9,14 | 0,00220 | 7,73 | 6,9 / 12,8 | 2,14 | **7,04** |
| r1 | M3 | 0,932 | 0,909 | 0,992 | 1,00 / 0,042 | 0,884 | 9,25 | 0,00199 | 8,02 | 8,6 / 14,3 | 0,52 | **6,76** |
| r2 | M1 | 0,955 | 0,922 | 0,981 | 1,00 / 0,021 | 0,900 | 9,39 | 0,00148 | 8,88 | 6,6 / 12,3 | 2,59 | **7,56** |
| r2 | M2 | 0,959 | 0,917 | 0,981 | 1,00 / 0,011 | 0,942 | **9,54** | 0,00207 | 7,90 | 6,8 / 12,5 | 2,39 | **7,35** |
| r2 | M3 | 0,942 | 0,919 | 0,992 | 1,00 / 0,032 | 0,895 | 9,33 | 0,00199 | 8,02 | 8,6 / 14,3 | 0,57 | **6,81** |

Holdout với 8b: **không chạy được** (§2.3b).

### 6.2 Edge (`qwen3-embedding-0.6b`), dev và holdout

| Vòng | PP | Tập | A | B | R@10 | U (unans / nhầm) | J | **Perf** | USD/câu | **Cost** | T p50 / p90 | **Time** | **Tổng** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| r0 | M1 | dev | 0,704 | 0,686 | 0,961 | 1,00 / 0,074 | 0,874 | 8,25 | 0,00157 | 8,70 | 3,3 / 4,3 | 8,16 | 8,34 |
| r0 | M2 | dev | 0,627 | 0,611 | 0,960 | 1,00 / 0,042 | 0,895 | 8,04 | 0,00214 | 7,81 | 3,6 / 4,7 | 7,84 | 7,93 |
| r0 | M3 | dev | 0,672 | 0,654 | 0,975 | 1,00 / 0,105 | 0,842 | 8,01 | 0,00204 | 7,94 | 5,4 / 6,4 | 6,14 | 7,52 |
| r0 | M1 | holdout | 0,521 | 0,477 | 0,914 | 0,75 / 0,167 | 0,733 | 6,69 | 0,00168 | 8,50 | 3,5 / 4,8 | 7,86 | 7,43 |
| r0 | M2 | holdout | 0,635 | 0,554 | 0,819 | 0,75 / 0,067 | 0,817 | 7,36 | 0,00224 | 7,67 | 4,0 / 5,3 | 7,37 | 7,44 |
| r0 | M3 | holdout | 0,488 | 0,443 | 0,947 | 0,75 / 0,133 | 0,750 | 6,67 | 0,00215 | 7,79 | 5,5 / 6,9 | 5,81 | 6,74 |
| **r3** | M1 | dev | 0,946 | 0,920 | 0,961 | 1,00 / 0,032 | 0,905 | 9,35 | 0,00157 | 8,70 | 3,4 / 4,4 | 8,10 | **8,88** |
| **r3** | M2 | dev | 0,925 | 0,877 | 0,965 | 1,00 / 0,032 | 0,926 | 9,31 | 0,00206 | 7,91 | 3,6 / 4,6 | 7,93 | **8,62** |
| **r3** | M3 | dev | 0,921 | 0,895 | 0,975 | 1,00 / 0,063 | 0,868 | 9,11 | 0,00204 | 7,94 | 5,4 / 6,5 | 6,03 | **8,05** |
| **r3** | M1 | holdout | 0,713 | 0,643 | 0,914 | 0,75 / 0,167 | 0,733 | 7,42 | 0,00168 | 8,50 | 3,6 / 4,8 | 7,82 | **7,79** |
| **r3** | M2 | holdout | 0,835 | 0,729 | 0,914 | 0,75 / 0,067 | 0,817 | **8,22** | 0,00219 | 7,74 | 3,8 / 5,2 | 7,50 | **7,92** |
| **r3** | M3 | holdout | 0,729 | 0,660 | 0,947 | 0,75 / 0,133 | 0,750 | 7,60 | 0,00215 | 7,79 | 5,6 / 7,1 | 5,63 | **7,15** |

- Token vào p50: M1 khoảng 4,7–4,9k; M2 khoảng 6,2–6,7k; M3 khoảng 4,8k (cộng router khoảng 2,5k).
- Ghép ngữ cảnh `t_det` p50 60–130 ms [ĐO, Python].
- Chi tiết từng hàng (có `by_cat`): `experiments/H/runs/rubric_r0_r1_r2_e06r0_e06r3.json`.

### 6.3 Đọc kết quả

1. **Thay đổi lớn nhất là vòng 1, và nó không thuộc tầng retrieval.** Lấy nhãn từ node chứa quote đưa A dev từ khoảng 0,70 lên khoảng 0,95 ở cả ba phương pháp.
   - Holdout cũng tăng (M1 0,52 → 0,71; M2 0,64 → 0,84) dù quy tắc chỉnh trên dev, nên đây không phải overfit.
   - Đây là bug ghép nhãn của pipeline F/G: các khối "toàn văn"/"phần đầu" mang `article=""`. Cần đưa cách sửa này vào thiết kế chính.
2. **Embedding 8b qua OpenRouter làm Time sụp.** Cộng thêm 3,3 s (p50) / 8 s (p95) đo thật, Time chỉ còn 0,5–2,7/10.
   - Kể cả Perf = 10, Tổng tối đa của M1-8b là 0,5·10 + 0,25·8,88 + 0,25·2,6 ≈ **7,87 < 8**.
   - Nếu đặt timeout 1,5 s như F/G đề xuất, phần lớn câu (p50 3,3 s > 1,5 s) sẽ rơi về đường FTS, và khi đó Perf của 8b không còn được dùng.
   - G đo FTS5 recall@5 cấp Điều chỉ 0,814, so với 0,961 của dense (`experiments/G/g3_latency.json`).
3. **8b chỉ hơn 0.6b rất ít trên dev sau r2:** Perf M1 9,39 so với 9,35; M2 9,54 so với 9,31.
   - Đổi 3–8 s latency lấy mức chênh này là không đáng. **Câu trả lời cho tranh chấp "embedding OpenRouter vs Workers AI" là edge.**
   - Cần đo lại recall bằng chính Workers AI (weight của Ollama có thể lượng tử hóa khác).
4. **Router LLM (M3) không đáng giữ.**
   - Perf dev không hơn M1/M2 (9,11–9,33).
   - Router chặn nhầm 2–3/95 câu có đáp án (`router: no doc`, vd nodoc_040, cx_vr_03) và 1/30 ở holdout (ho_pp_05).
   - Câu unanswerable nó bắt được thì cổng tất định cũng đã bắt.
   - Nó tốn thêm khoảng 2 s và 1 lời gọi. Kết quả này ủng hộ lập trường của G ở debate 2.
5. **M1 và M2 sát nhau, và đổi chỗ giữa dev với holdout.**
   - Dev: M1 8,88 > M2 8,62. Phần chênh chủ yếu đến từ Cost/Time (M2 dùng nhiều hơn khoảng 1,5k token); Perf gần như bằng nhau (9,35 so với 9,31).
   - Holdout: M2 7,92 > M1 7,79, nhờ Perf 8,22 so với 7,42.
   - Khác biệt ở holdout nằm ở 4 câu. Ở ho_md_01, ho_md_05 và ho_mh_01, bước hợp nhất BM25 cấp văn bản kéo đúng văn bản thứ hai hoặc Điều dẫn chiếu. Ở ho_md_06, M1 bị cổng tỉnh chặn nhầm.
   - Với n=30, 4 câu tương ứng khoảng ±0,13 A. Đây là tín hiệu, chưa có ý nghĩa thống kê.

## 7. Tự phản biện theo vòng

- **Sau r0:** A thấp ở cả ba là do lỗi gán nhãn, không phải lỗi retrieval (R@10 ≥0,96). Nếu dừng ở r0 sẽ kết luận sai rằng "retrieval hỏng". Các ngưỡng cổng (0,40/0,57 cho 0.6b, 0,45/0,62 cho 8b) đều suy ra từ dev.
- **Sau r1:**
  - Quy tắc "Khoản = dòng N. trước quote" chưa được kiểm trên văn bản có Khoản nằm trong bảng.
  - B tăng có thể một phần do trùng quy ước của gold (gold cũng gán theo Điều gần nhất).
  - Chính sách "insufficient + có claim hợp lệ thì vẫn từ chối" được chọn trên dev: biến thể `e06r1insuff` cho A +0,02 nhưng mất 1/4 unanswerable.
- **Sau r2:**
  - Sửa quote "[...]"/"; " là nới lỏng kiểm chứng: mỗi đoạn ≥8 ký tự vẫn phải khớp nguyên văn và đúng thứ tự. Rủi ro là hai đoạn ngắn rời nhau ghép thành một ý sai mà vẫn qua kiểm.
  - `UNITS=dense` của M2 xuất phát từ 3 câu dev, nên là điểm dễ overfit nhất. Holdout r3 M2 vẫn tốt hơn M1, nên chưa thấy dấu hiệu gây hại.
- **Sau r3:**
  - "Đổi embedding" là thay đổi hạ tầng, không phải cải tiến phương pháp. Nó được đưa vào vì rubric chấm hệ thống thật.
  - Phần Time của edge (0,15 s) hoàn toàn là [ƯT]. Nếu Workers AI thực tế mất 0,5 s thì Time giảm 0,35 và M2 holdout tụt về khoảng 7,8.
- **Chung:**
  - Judge là luna chấm luna (cùng họ với bộ sinh), và luna mạnh hơn flash-lite. Vì vậy J (35% Perf), A và B có thể lạc quan so với prod.
  - Holdout chỉ có 30 câu có đáp án: 1 câu ≈ 0,033 A ≈ 0,1 Perf ≈ 0,05 Tổng. Mọi chênh lệch dưới khoảng 0,15 Tổng nên coi là hòa.

## 8. Khuyến nghị

**Chọn M2, hybrid đa tầng (cấu hình r3):** edge embedding; RRF BM25/dense ở cấp văn bản; xếp hạng Điều bằng dense; slice Khoản/dòng bảng có scale-up; nhãn lấy từ node chứa quote.

Lý do:
1. **Điểm holdout cao nhất** (Tổng 7,92, Perf 8,22).
   - Holdout là tập duy nhất không bị tune, và M2 thắng đúng ở các nhóm yếu đã biết từ 05/debate 2 (multi_doc, multi_hop).
   - Trên dev, M1 cao hơn 0,26 chủ yếu vì rẻ hơn khoảng 1,5k token/câu; Perf hai bên ngang nhau.
2. **M2 có sẵn đường lexical** (FTS5 trên D1). Nếu embedding chậm hoặc lỗi, đúng rủi ro lớn nhất của 8b/OpenRouter, hệ vẫn chọn được văn bản. M1 mất hẳn đường truy hồi trong tình huống này.
3. **Không thêm lời gọi LLM.** M3 thêm 1 lời gọi, khoảng 2 s, và chặn nhầm câu có đáp án.

**Việc tiếp theo cho M2:** cắt khoảng 1,5k token, ví dụ giảm PICK_SL từ 3 xuống 2 hoặc chỉ lấy slice ở văn bản đầu. Mỗi 1k token vào bớt được khoảng 0,0003 USD và 0,07 s [ƯT]. Đo lại trên dev, rồi chạy holdout một lần.

**Nếu bắt buộc dùng 8b qua OpenRouter:** chỉ nên dùng làm đường thứ cấp (timeout 1,5 s, quá hạn thì dùng FTS-only của M2). Không nên chờ embed trên đường nóng.

## 9. Rủi ro còn mở

- **Holdout với 8b chưa đo**, vì quyền gọi OpenRouter bị chặn. Cần người dùng cho phép khoảng 0,0001 USD để nhúng 34 câu.
- **Latency Workers AI / Vectorize / D1 chưa đo** từ một Worker thật. Time của edge dựa trên 0,15 s + 0,05 s [ƯT]. Recall của 0.6b mới đo bằng weight của Ollama, chưa đo bằng weight của Workers AI.
- **ho_un_04 (Cửa Hội vs Cửa Lò):** cả ba phương pháp đều trả lời một câu không có đáp án. Cổng neo bỏ sót vì "Cửa Hội" không có dạng "Tên + số", nên U_unans holdout chỉ đạt 0,75.
- **Bảng/phụ lục:**
  - ho_ta_02 và ho_ta_05 bị từ chối ở cả ba phương pháp.
  - ho_ta_05 có R=0 ở M1/M2, tức slice dòng bảng chưa kéo được.
  - ho_pp_04 có J=2 nhưng A=0, nhiều khả năng do lệch quy ước nhãn.
  - Cần xem lại nhãn phụ lục/section.
- **Cổng tỉnh chặn nhầm câu nhắc nhiều tỉnh** (ho_md_06 ở M1, câu nhắc hai tỉnh). Nên chỉ chặn khi *mọi* tỉnh trong câu đều lệch.
- **validity_reasoning:** J chỉ ở mức 1/2 ở cả ba (ho_vr_01..03), vì Điều hiệu lực nằm ở `support_refs` theo thiết kế chứ không ở `cited_refs`. score.py không phạt precision, nên đưa `support_refs` vào sẽ "ăn điểm" A. Tôi cố ý không làm; cần quyết định quy ước.
- **Token = ký tự/3** chưa đo bằng tokenizer thật của flash-lite. Wall-clock của LLM là mô hình khớp từ debate 1.
- Code H dùng bản copy pipeline của G/F. Quy tắc nhãn-từ-quote (r1) cần đưa vào parser/verify chính thức, kèm golden test.

## 10. File trong `C:\LegalRAG\experiments\H\`

| File | Vai trò |
|---|---|
| `h_core.py` | 3 phương pháp (M1/M2/M3), embedding 8b (cache) hoặc 0.6b (Ollama), ghép ngữ cảnh, verify v1/v2. Chạy theo `--method --set --tag --cfg` |
| `llm.py` | gọi `codex exec -m gpt-6-luna` (stdin, read-only, thư mục rỗng); cache theo sha1 vào `llm_cache.json` (chỉ lưu output) |
| `judge.py` | judge 0/1/2, lô 6 câu cố định theo id → `runs/*.judge.json` |
| `rubric.py` | rubric /10 §2 → bảng + `runs/rubric_*.json` |
| `errors.py` | liệt kê lỗi **dev** (có assert chặn chạy trên holdout) |
| `inspect_q.py` | dựng lại prompt của một câu dev và xem output LLM đã cache (không gọi LLM) |
| `test_h.py` | self-check các hàm thuần (quote, Khoản, slice, parse JSON) |
| `vendor/` | bản copy đóng băng: `g_pipeline.py` (= G/pipeline_final.py), `f_tree.py`, code của C; đường dẫn trỏ `C:\LegalRAG` |
| `qemb_8b.npz` | query embedding 8b của 99 câu dev (copy từ `G/pipeline_qemb_cache.npz`) |
| `qemb_06b.npz` | query embedding 0.6b (Ollama local), dev + holdout |
| `runs/{tag}_{M}_{set}.jsonl` | dự đoán theo format score.py, kèm calls, token, t_det, sel, abstain_reason. Tag: `r0,r1,r2` = 8b dev; `e06r0,e06r1,e06r3` = 0.6b; `e06r1insuff` = thử chính sách insufficient |
| `runs/*.judge.json`, `runs/rubric_r0_r1_r2_e06r0_e06r3.json` | điểm judge và bảng rubric cuối; các `rubric_*.json` khác là bản trung gian |

Tái lập (ví dụ M2 r3 holdout), chạy từ thư mục `experiments\H`:
```
set PYTHONDONTWRITEBYTECODE=1
..\C\.venv\Scripts\python.exe h_core.py --method M2 --set holdout --tag e06r3 --cfg "{\"EMB\":\"06b\",\"S1_HARD\":0.40,\"S1_LOW\":0.57,\"VERIFY\":\"v2\",\"PARSE\":\"v2\",\"QUOTE\":\"v2\",\"UNITS\":\"dense\"}"
..\C\.venv\Scripts\python.exe judge.py runs\e06r3_M2_holdout.jsonl
..\C\.venv\Scripts\python.exe rubric.py e06r3
```

## Nguồn

- MacRAG (truy hồi slice rồi scale-up đa tầng): https://arxiv.org/abs/2505.06569
- NOWJ@COLIEE 2025 (lọc lexical-semantic rồi LLM phân tích): https://arxiv.org/abs/2509.08025
- LegalReasoner (LLM duyệt cây điều khoản): https://arxiv.org/abs/2506.07443
- DRiLL @ VLSP 2025 (BM25 + bge-m3 trên chunk có tiêu đề Luật/Chương/Điều): https://preview.aclanthology.org/anlp-naacl/2025.vlsp-1.20.pdf
- Qwen3 Embedding (MRL): https://arxiv.org/abs/2506.05176 ; BGE-M3: https://arxiv.org/abs/2402.03216
- Giá gemini-3.1-flash-lite (0,25/1,50 USD/M, mức Google AI Studio/Vertex): https://openrouter.ai/google/gemini-3.1-flash-lite
- Workers AI qwen3-embedding-0.6b (0,0118 USD/M token): https://developers.cloudflare.com/workers-ai/models/qwen3-embedding-0.6b/
- Vectorize pricing: https://developers.cloudflare.com/vectorize/platform/pricing/
- Mô hình latency flash-lite: `docs/research/debate/D_round3.md` §3. Latency embed 8b: `experiments/C/exp8_latency.json`. FTS5: `experiments/G/g3_latency.json`.
