# 04 — Phương pháp hỏi đáp: kết quả debate (2 agent Opus, 3 vòng)

Đầu vào: `01_document_structure.md`, `02_ocr_evaluation.md`, `03_source_tracking.md`, bộ eval `data/eval/legal_benchmark_*.jsonl`.

## Kết luận một dòng
Structure-first: cây điều khoản có ID chuẩn + bảng hiệu lực + đồ thị tham chiếu trích bằng regex, router 3 tầng, hybrid search chỉ khi câu hỏi không nêu văn bản. **Không** GraphRAG kiểu LLM, **không** KV-cache/CAG, **không** JEPA, **không** fine-tune ở v1.

## Dữ kiện quyết định
- Corpus ~3.4M ký tự ≈ 1M token; median văn bản ~6k token, p90 ~23k, max ~50k. ~1.162 Điều trong 85 file; TB/CĐ/CT/KH không có Điều.
- Eval 25 câu: 24/25 nêu số hiệu, chỉ 1 câu nêu Điều; 4 câu tham chiếu Mục I/II của kế hoạch. **Không có câu không-nêu-văn-bản và câu về hiệu lực/sửa đổi** → bộ eval hiện tại không đo được phần khó.

## Thiết kế thống nhất
1. **Ingest (từng văn bản, deterministic):** parse docx → header (số hiệu, loại, cơ quan, ngày ban hành/hiệu lực) → cây Chương/Mục/Điều/Khoản/Điểm, ID dạng `75/2026/NĐ-CP#D5.K2.a`; văn bản con (Quy định/Quy chế kèm QĐ) thành node riêng; Phụ lục, bảng tách chunk riêng. Hash từng Điều để diff.
2. **Đồ thị tham chiếu bằng regex:** `amends / replaces / repeals / guides / refers / consolidates` kèm ngày hiệu lực. Câu sửa đổi regex không bắt được → hàng đợi, LLM trích một lần cho riêng văn bản đó, cache lại.
3. **Phiên bản (Work/Expression, SAT-Graph RAG arXiv 2505.00039):** mỗi điều khoản có `valid_from/valid_to/superseded_by`, không xoá gì. VBHN vẫn được index (văn bản sạch, dễ match) nhưng **chỉ để hiển thị**; trích dẫn luôn trỏ văn bản gốc + văn bản sửa đổi (VBHN không có giá trị pháp lý). VBHN chỉ coi là "bản hiện hành" nếu ngày hợp nhất ≥ ngày hiệu lực của edge `amends` mới nhất.
4. **Chunk:** 1 Điều/chunk, tách Khoản nếu >512 token; Mục/Phần cho kế hoạch, phụ lục; prefix breadcrumb (số hiệu › tên › Chương › Điều) thay cho contextual retrieval tốn LLM.
5. **Router 3 tầng** (as_of mặc định = hôm nay, mọi tầng mở rộng 1 bước theo edge amends/guides còn hiệu lực):
   - (a) Nêu Điều/Khoản → lấy đúng node + cha/anh em. Không gọi embedding.
   - (b) Nêu văn bản, không nêu Điều → lọc theo văn bản; ≤8k token gửi nguyên văn bản, lớn hơn thì hybrid trong văn bản, top 8, không rerank.
   - (c) Không nêu gì → BM25 (âm tiết + bigram) ∥ dense → RRF → lọc hiệu lực → top 8 → reranker hosted (bật bằng flag nếu recall@8 +≥3 điểm, ≤+400 ms).
   - Độ tin cậy thấp / validator fail → tối đa 2 vòng agentic, trần cứng 4 s.
6. **Sinh + kiểm tra:** LLM tầm trung qua OpenRouter, system prompt cố định để ăn prefix cache. Trích dẫn bằng ID chuẩn; validator kiểm tra ID tồn tại, còn hiệu lực tại as_of, câu trích khớp nguồn → sai thì sinh lại 1 lần rồi từ chối trả lời. Câu trả lời ghi rõ tình trạng hiệu lực + văn bản sửa đổi.
7. **Cache câu trả lời:** key = (câu hỏi chuẩn hoá, ngày as_of, phiên bản model+prompt); bảng `cache_cites(cache_id, provision_id)`. Mỗi lần ingest: xoá entry trích dẫn điều khoản bị văn bản mới sửa/thay/bãi bỏ + toàn bộ entry tầng (c). TTL dự phòng (24h–7 ngày). **Không** dùng corpus_version trong key (ingest liên tục → hit rate ≈ 0).
8. **Ingest tăng dần:** chỉ embed lại Điều đổi hash, cập nhật edge + hiệu lực trong cùng 1 transaction; không có bước dựng lại toàn cục. Đổi model embedding = embed lại ~1M token, vài xu, vài phút.
9. **Độ trễ mục tiêu (ước tính, chưa đo):** tầng (a)(b) TTFT <1 s; tầng (c) 1.2–1.8 s; p95 <3 s.

## Điểm hai bên chéo nhau — orchestrator chốt
**Store: một Postgres managed (Neon) = nguồn sự thật + pgvector (halfvec, HNSW) + BM25 qua extension `lakebase_text`.**
- A quay lại Qdrant ở vòng 3 chủ yếu vì "Postgres không có BM25 thật". Đã kiểm tra: Neon có `lakebase_text` (index `lakebase_bm25`, xếp hạng BM25, Block-Max WAND) trên `tsvector` chuẩn → nạp token âm tiết + bigram tự tách vào `tsvector` (config `simple`) là được ([docs](https://neon.com/docs/extensions/lakebase-text)).
- Một store = 1 transaction cho hiệu lực/edge/chunk/vector, không có đường sync, container Cloudflare giữ stateless.
- Ngưỡng xem lại (thêm Qdrant làm index phái sinh): >5M vector hoặc p95 retrieval >300 ms.

## Bị loại (v1) và lý do
| Phương án | Lý do |
|---|---|
| GraphRAG / LightRAG / HippoRAG (LLM trích thực thể) | Index tốn ~1000× vector RAG (MS LazyGraphRAG blog), community phải tính lại khi thêm văn bản, edge do LLM có thể bịa. Đồ thị tham chiếu pháp lý vốn đã tường minh → regex chính xác hơn. |
| KV-cache reuse (TurboRAG 2410.07590, CacheBlend 2405.16444, ...) / CAG (2412.15605) | KV ~57–147 KB/token → 57–147 GB cho 1M token; gắn chặt 1 model; cần GPU (Containers chỉ CPU); mỗi lần sửa đổi phải invalid; chỉ tiết kiệm prefill ~0.2–0.5 s. Dùng prefix cache phía provider thay thế. |
| Model nhỏ làm generator | Model nhỏ kém ở long context (LaRA 2502.09977). |
| JEPA (LLM-JEPA 2509.14252) | Là objective huấn luyện, không có retriever dùng ngay; contrastive fine-tune embedder làm cùng việc. |

## Việc cần làm trước khi tin con số nào
1. Bổ sung eval: ~30–50 câu không nêu văn bản + ~20 câu hiệu lực/sửa đổi. Metric: citation exact-match (văn bản+Điều+Khoản), đúng hiệu lực, recall@8, p95 TTFT.
2. Sweep ngưỡng gửi nguyên văn bản (8k/16k/24k) và ablation reranker.
3. Kiểm tra OpenRouter upstream có prefix caching thật không; kiểm tra `lakebase_text` với token tiếng Việt tự tách.

## v2 (khi có dữ liệu)
Fine-tune embedder/reranker trên hard negative pháp luật VN (arXiv 2507.14619); distill router/generator nhỏ từ trace đã qua validator; vLLM + LMCache cho VBHN "nóng" chỉ khi đo thấy cần.
