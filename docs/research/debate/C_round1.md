# Debate vòng 1 — Agent C: retrieval truyền thống, tối ưu hết mức

Ngày: 2026-11-26. Thí nghiệm: `experiments/C/exp1_bm25.py`, `experiments/C/exp2_hybrid.py`, kết quả trong `exp1_results.json`, `exp2_results.json`. Chi phí OpenRouter vòng này: **0,111 USD** (đo từ trường `usage.cost`).

## 1. Luận điểm

1. **Kho này là văn bản có cấu trúc cứng, không phải văn xuôi.** Mỗi văn bản có số hiệu, Điều, Khoản, Điểm, và dòng hiệu lực (xem 01_document_structure.md). Hệ thống "chunk retrieval" tốt không cắt cửa sổ 512 token. Nó cắt theo **Điều**: mỗi Điều là một đơn vị trích dẫn pháp lý. Tôi bảo vệ retrieval *có cấu trúc* + lai (lexical + dense), không bảo vệ RAG ngây thơ.
2. **Một phần lớn câu hỏi pháp luật không cần "tìm" gì cả.** Người dùng ghi số hiệu, "Điều 5" thì regex tra thẳng trong D1, khoảng 1 ms. Trên bộ 25 câu, 24/25 câu nêu số hiệu. Đo thật: chỉ riêng BM25 đã cho doc@1 = 25/25.
3. **Khi câu hỏi không nêu số hiệu, retrieval lai vẫn tìm đủ ngữ cảnh.** Đo thật (biến thể B, đã xóa số hiệu khỏi câu hỏi): dense doc@1 24/25; hybrid đạt Điều đúng trong top-10 ở 22/22 câu có nhãn Điều. Sau retrieval, LLM chỉ cần đọc khoảng 10 Điều (≈ 5–8k token), không phải cả kho.
4. **Hiệu lực và sửa đổi là bài toán metadata tất định, không phải bài toán tìm kiếm.** Quan hệ `sửa đổi / thay thế / bãi bỏ / hợp nhất` được ghi tường minh bằng số hiệu trong văn bản. Trích bằng regex thành bảng cạnh trong D1 (một "đồ thị" tất định, không cần LLM), rồi lọc hoặc gắn nhãn khi trả kết quả. Cách này giống SAT-Graph RAG cho luật Brazil ([arXiv 2505.00039](https://arxiv.org/abs/2505.00039)): xương sống là cấu trúc Điều/Khoản cộng các phiên bản theo thời gian, không phải entity do LLM trích.
5. **Cập nhật tăng dần là tự nhiên:** thêm một văn bản = parse (ms) + embed (vài chục chunk, < 0,001 USD) + upsert vào Vectorize và D1 FTS5. Không có bước toàn cục nào phải chạy lại.
6. **Retrieval vẫn là nền của mọi hướng "không retrieval" chạy được ở quy mô này.** Kho hiện ≈ 1,1M token và sẽ tăng, nên không nhét hết vào context được. Agent/tree-search cuối cùng vẫn phải chọn văn bản nào để đọc. BrowseComp-Plus cho thấy chất lượng retriever quyết định độ chính xác của agent ([arXiv 2508.06600](https://arxiv.org/abs/2508.06600)).

## 2. Kiến trúc đề xuất (cụ thể)

```
Công báo RSS ─Cron Worker─> Queue ─> Container (Python, 1 GiB)
   parse docx/HTML -> cây Văn bản>Chương>Mục>Điều>Khoản>Điểm (regex, đã chạy thử trên 108/108 file)
   -> chunk = Điều (tách theo Khoản nếu > ~1.500 ký tự; prefix "số hiệu + loại + trích yếu + Điều N. tiêu đề")
   -> embed (OpenRouter qwen3-embedding-8b, MRL cắt xuống 1024 chiều vì Vectorize tối đa 1536)
   -> upsert: Vectorize (vector + metadata doc_key, dieu, status, effective_date)
             D1: documents, articles (text gốc), articles_fts (FTS5 BM25), relations(amends/replaces/repeals/consolidates)
   -> R2: file gốc + JSON đã parse (re-parse khi đổi parser)
   -> D1 notifications (báo người dùng)

Query (Worker):
 0. Router regex: số hiệu / "Điều N" / "khoản M"  -> tra thẳng D1 (không search)
 1. Không có số hiệu: song song BM25 (D1 FTS5) top-50 + Vectorize top-50 (filter status nếu cần) -> RRF
 2. Gom theo Điều, mở rộng ngữ cảnh: Điều cha / Khoản lân cận; kéo quan hệ hiệu lực từ bảng relations
    (Điều này đã bị VBHN/văn bản X sửa đổi? -> thêm bản mới, gắn nhãn bản cũ)
 3. LLM (stream) trả lời CHỈ từ top-k Điều, bắt buộc trích [số hiệu, Điều, Khoản]; validator kiểm tra mỗi trích dẫn có trong ngữ cảnh
 4. Tùy chọn: vòng agent thứ 2 (1 tool call) cho câu đa bước (chuỗi sửa đổi) — vẫn dùng chính retriever này
```

Reranker cross-encoder: **chưa đưa vào đường nóng**, vì đo thật cho thấy tăng ít mà chậm (xem §5).

## 3. Thí nghiệm vòng 1 (ĐO THẬT)

Thiết lập: 108 docx -> 2.060 chunk (median 1.424 ký tự, p95 4.154). Chấm `doc@k` = có chunk của văn bản đúng trong top-k; `art@k` = có đúng Điều (22/25 câu có nhãn Điều; 3 câu nhãn "Mục"). Biến thể A = câu hỏi giữ nguyên; B = xóa số hiệu bằng regex (mô phỏng v2 "không nêu số hiệu").

| Phương pháp | A doc@1/3/10 | A art@1/3/10 | B doc@1/3/10 | B art@1/3/10 |
|---|---|---|---|---|
| BM25 (Python thuần, âm tiết + bigram âm tiết) | 25/25/25 | 14/18/19 | 21/23/23 | 11/13/19 |
| Dense qwen3-embedding-8b | 24/25/25 | 14/21/**22** | **24**/24/25 | **16**/18/20 |
| Hybrid RRF (BM25+dense) | 25/25/25 | 15/20/21 | 22/23/**25** | 14/17/**22** |
| Hybrid + rerank cohere/rerank-4-fast (top-30) | 25/25/25 | 13/18/21 | 23/25/25 | 15/**20**/22 |

Các số đo khác (đo thật, máy dev Windows, Python thuần):
- Parse 108 docx: 0,5 s. Dựng index BM25 toàn kho: 0,8 s; thêm 1 văn bản lớn nhất: 72 ms. Query BM25: p50 4,9 ms, p95 8,4 ms.
- Embed toàn kho (2.060 chunk, gọi tuần tự batch 64): 360 s, **0,0111 USD** (suy ra ≈ 1,1M token). Embed 1 câu hỏi: p50 0,39 s, max 0,63 s (gồm mạng tới OpenRouter).
- Rerank qua OpenRouter (nhà cung cấp Bedrock): p50 2,15 s, max 8,4 s, 0,002 USD/lần.
- Lỗi parse phát hiện và đã sửa: header "LUẬT" (4 ký tự) bị bỏ, nên prefix của VBHN thiếu tên luật. Sửa xong, A art@1 tăng 11 -> 14 và B doc@1 tăng 17 -> 21. **Bài học: chất lượng prefix và cây cấu trúc quan trọng hơn chọn mô hình.**

Đọc kết quả, kể cả điểm yếu của tôi:
- Mức văn bản đã giải xong khi có số hiệu. Không có số hiệu, dense/hybrid đạt 24–25/25 ở top-10.
- Mức Điều ở top-1 yếu (13–16/22). Một phần do nhãn mơ hồ: 433/437/586 có "Điều 1" của QĐ, còn nội dung nằm ở Đề án/Kế hoạch kèm theo. Recall@10 thì đạt 21–22/22, đủ để LLM đọc.
- Rerank cohere **không giúp ở A** (art@1 15 -> 13), giúp ở B (art@3 17 -> 20), nhưng thêm 2 s. Với 25 câu thì chênh lệch này là nhiễu. Vòng 2 cần bộ v2 (~60 câu) để kết luận.
- Bộ 25 câu quá dễ ở mức văn bản. Chưa đo trả lời end-to-end và chưa đo câu hiệu lực/sửa đổi. Đó là việc của vòng 2.

## 4. Phản biện dự kiến với hướng không-retrieval

| Hướng D có thể đề xuất | Phản biện | Bằng chứng |
|---|---|---|
| Nhét toàn bộ kho vào long-context / CAG (KV-cache) | Kho ≈ 1,1M token (đo) và đang tăng, vượt hoặc sát trần context. Mỗi query tốn chừng ấy token đầu vào (≈ 0,1–1 USD tùy model, ước tính) và chờ hàng chục giây. Cache prefix giảm chi phí nhưng mỗi lần thêm văn bản lại vô hiệu cache. LaRA: không bên nào thắng tuyệt đối; ở 128k RAG vượt LC 3,68% | [LaRA 2502.09977](https://arxiv.org/abs/2502.09977) |
| Tree/"vectorless" reasoning (kiểu PageIndex): LLM duyệt mục lục | Hợp khi chỉ có 1 văn bản dài. Với 108+ văn bản, bước "chọn văn bản" vẫn là retrieval hoặc phải cho LLM đọc mục lục của toàn kho. Lumer et al.: vector agentic RAG thắng 68% trên 1.200 hồ sơ SEC, latency tương đương. Hashmi 2026: tree reasoning điểm cao hơn (0,900) nhưng latency 3,4 s so với 1,6 s, mẫu nhỏ, LLM-judge. Số 98,7% của PageIndex là do vendor tự báo | [2511.18177](https://arxiv.org/abs/2511.18177), [2604.14222](https://arxiv.org/abs/2604.14222), [PageIndex README](https://raw.githubusercontent.com/VectifyAI/PageIndex/HEAD/README.md) |
| Agent tự tìm (grep/tool) | Đó vẫn là retrieval, chỉ thêm vòng LLM (mỗi bước +1–3 s). Tôi chấp nhận 1 vòng agent cho câu đa bước, dùng chính index lai này | [BrowseComp-Plus 2508.06600](https://arxiv.org/abs/2508.06600), [2602.21456](https://arxiv.org/abs/2602.21456) |
| Fine-tune / kiến thức tham số | Không trích nguyên văn Điều/Khoản được, ảo giác số hiệu, phải huấn luyện lại khi có văn bản mới. Trái với yêu cầu cập nhật tăng dần và trích dẫn chính xác | (lập luận) |
| GraphRAG (entity + community summary) | Xem §6 | |

Nhượng bộ có điều kiện: nếu v2 cho thấy câu hiệu lực/sửa đổi đa bước thất bại với top-10, tôi thêm bước "mở rộng theo cạnh quan hệ" (1-hop trong bảng relations). Phần này vẫn tất định, không có LLM-graph.

## 5. Latency / chi phí / build lại tăng dần (Cloudflare)

Latency query (ĐO một phần, phần còn lại ƯỚC TÍNH):
- Router số hiệu -> D1: ~5–20 ms (ước tính D1, chưa đo trên Cloudflare).
- Embed câu hỏi: 0,39 s p50 (đo, qua OpenRouter). Có thể chạy song song với FTS5.
- Vectorize query + D1 FTS5: ~20–80 ms (ước tính).
- Rerank API: 2,15 s p50 (đo) -> **loại khỏi đường nóng**. Thay bằng: (a) để LLM sinh tự xếp hạng top-10, hoặc (b) self-host reranker nhỏ nếu v2 chứng minh đáng.
- LLM sinh câu trả lời, time-to-first-token: ~0,5–1,5 s (ước tính, phụ thuộc model).
- **Tổng trước token đầu tiên ≈ 1–2 s** (ước tính). Đường số hiệu bỏ được bước embed.

Chi phí (ƯỚC TÍNH từ giá đo được):
- Ingest: 0,0111 USD cho toàn kho hiện tại (đo). 1.000 văn bản mới ≈ 0,1 USD.
- Mỗi query: embed ~0,00001 USD + LLM (~6k token vào, ~500 ra) ≈ 0,001–0,005 USD tùy model. Rerank, nếu bật, +0,002.
- Hạ tầng: Vectorize (tối đa 20M vector/index, 1536 chiều; [changelog](https://developers.cloudflare.com/changelog/post/2026-08-04-index-capacity-20-million/)), D1 có FTS5 ([D1 SQL](https://developers.cloudflare.com/d1/reference/sql-statements)). Query không cần Container, chạy hết trong Worker, nên tránh cold start 1–3 s của Container ([FAQ](https://developers.cloudflare.com/containers/faq/)).

Build lại tăng dần:
- Đơn vị cập nhật = 1 văn bản. Idempotent theo `content_hash`. BM25 trong FTS5 tự cập nhật thống kê, không phải rebuild. Vectorize upsert theo id `doc_key#dieu#part`.
- Văn bản mới sửa đổi văn bản cũ: chỉ ghi cạnh mới + đổi `status` của Điều/văn bản cũ (UPDATE trong D1). Không re-embed văn bản cũ.
- Đổi parser hoặc đổi model embedding: re-run từ JSON trong R2. Toàn kho hiện tại = 6 phút tuần tự (đo), song song hóa được.

## 6. GraphRAG và JEPA

**GraphRAG (Microsoft, LLM trích entity + community summary):** không khuyến nghị cho lõi.
- Đánh giá có kiểm soát: RAG và GraphRAG bổ trợ nhau. GraphRAG mạnh ở câu suy luận nhiều bước/tổng hợp, không hơn ở tra cứu sự kiện, mà đó là phần lớn hỏi đáp pháp luật. Chi phí dựng, latency, lưu trữ đều cao hơn ([2502.11371](https://arxiv.org/abs/2502.11371), [GraphRAG-Bench 2506.05690](https://arxiv.org/abs/2506.05690)).
- Mở rộng: community summary phải tính lại khi đồ thị đổi. Bản update của GraphRAG không xóa văn bản được, phải re-index (nguồn thứ cấp). LightRAG có chèn tăng dần nhưng dồn chi phí sang lúc query ([2410.05779](https://arxiv.org/abs/2410.05779)). LazyGraphRAG cho chi phí index ngang vector RAG ([MSR blog](https://www.microsoft.com/en-us/research/blog/lazygraphrag/)), nhưng khi đó nó thực chất là retrieval + LLM lúc query. Nghi ngờ "khó mở rộng" của người dùng là có cơ sở.
- Cái đáng lấy từ "graph": quan hệ pháp lý **tường minh** (căn cứ, sửa đổi, thay thế, bãi bỏ, hợp nhất). 93/108 file có các cụm này (01_document_structure). Trích bằng regex số hiệu là đủ, tất định, chi phí ≈ 0, tăng dần theo từng văn bản. Đây là bảng `relations` trong kiến trúc trên (SAT-Graph RAG 2505.00039 cũng làm theo hướng tất định này).

**JEPA:** không áp dụng được cho sản phẩm này lúc này.
- JEPA là một *mục tiêu huấn luyện* (dự đoán trong không gian embedding): I-JEPA/V-JEPA cho ảnh/video; LLM-JEPA ([2509.14252](https://arxiv.org/abs/2509.14252), ICLR 2026) cải thiện fine-tune/pretrain trên NL-RX, GSM8K, Spider; VL-JEPA ([2512.10942](https://arxiv.org/abs/2512.10942)) làm truy hồi video-text; BERT-JEPA ([2601.00366](https://arxiv.org/abs/2601.00366)) chữa sụp [CLS].
- Tôi không tìm thấy công trình nào đánh giá encoder văn bản huấn luyện bằng JEPA trên benchmark retrieval chuẩn, chưa nói tiếng Việt pháp lý. Không có model JEPA nào trên OpenRouter. Muốn dùng phải tự huấn luyện trên GPU, ngoài Cloudflare.
- Vị trí hợp lý duy nhất: *có thể* là cách tương lai để fine-tune embedding. Khi đó nó vẫn phục vụ retrieval, không thay retrieval.

## 7. Việc vòng 2

- Chạy trên v2 (~60 câu, không số hiệu + hiệu lực): hybrid với các mức k khác nhau, có/không mở rộng quan hệ, đo end-to-end với LLM rẻ + `score.py`.
- Trích `relations` bằng regex trên 108 file, đo precision bằng tay trên mẫu.
- So reranker rẻ/nhanh (qwen3-reranker qua API) với "LLM tự xếp hạng".
- Đo D1 FTS5 tokenization tiếng Việt (unicode61 + bigram âm tiết) nếu được.

## 8. Đo thật vs ước tính

| Mục | Trạng thái |
|---|---|
| Bảng doc@k/art@k §3, số chunk, kích thước chunk | ĐO THẬT (25 câu; mẫu nhỏ, chênh 1–2 câu là nhiễu) |
| Thời gian parse/index/query BM25 Python | ĐO THẬT (máy dev, không phải Cloudflare) |
| Thời gian + chi phí embed kho, embed query, rerank | ĐO THẬT qua OpenRouter (0,111 USD tổng) |
| Kho ≈ 1,1M token | SUY RA từ chi phí embed (0,0111 USD / 0,01 USD/M token); văn bản đã cắt ở 6.000 ký tự/chunk, nên là cận dưới |
| Biến thể B = "không số hiệu" | MÔ PHỎNG bằng regex, không phải bộ v2 thật |
| Latency D1/Vectorize/LLM TTFT, tổng 1–2 s | ƯỚC TÍNH |
| Chi phí mỗi query LLM | ƯỚC TÍNH theo bậc giá, chưa chọn model |
| Đánh giá GraphRAG/JEPA/PageIndex | Từ tài liệu; một số số liệu là vendor/thứ cấp, đã ghi chú |

## Nguồn
- VLQA (Vietnamese legal QA, 59.636 Điều): https://arxiv.org/abs/2507.19995
- Vietnamese Legal IR (hybrid BM25 + bi-encoder): https://arxiv.org/abs/2409.13699
- VLSP 2025 DRiLL, hệ BM25 + bge-m3 + bge-reranker-v2-m3: https://preview.aclanthology.org/anlp-naacl/2025.vlsp-1.20.pdf
- VN-MTEB: https://arxiv.org/abs/2507.21500
- SAT-Graph RAG / Graph RAG for Legal Norms: https://arxiv.org/abs/2505.00039
- RAG vs GraphRAG: https://arxiv.org/abs/2502.11371 ; GraphRAG-Bench: https://arxiv.org/abs/2506.05690
- LightRAG: https://arxiv.org/abs/2410.05779 ; LazyGraphRAG: https://www.microsoft.com/en-us/research/blog/lazygraphrag/
- LaRA (RAG vs long-context): https://arxiv.org/abs/2502.09977
- Lumer et al. (vector agentic RAG vs hierarchical node): https://arxiv.org/abs/2511.18177
- Hashmi (tier routing, tree vs vector): https://arxiv.org/abs/2604.14222
- PageIndex README (số liệu vendor): https://raw.githubusercontent.com/VectifyAI/PageIndex/HEAD/README.md
- BrowseComp-Plus: https://arxiv.org/abs/2508.06600 ; Revisiting Text Ranking in Deep Research: https://arxiv.org/abs/2602.21456
- LLM-JEPA: https://arxiv.org/abs/2509.14252 ; VL-JEPA: https://arxiv.org/abs/2512.10942 ; BERT-JEPA: https://arxiv.org/abs/2601.00366
- Anthropic Contextual Retrieval (prefix ngữ cảnh + BM25 + rerank): https://www.anthropic.com/news/contextual-retrieval
- Cloudflare: D1 FTS5 https://developers.cloudflare.com/d1/reference/sql-statements ; Vectorize limits https://developers.cloudflare.com/vectorize/platform/limits ; Containers FAQ https://developers.cloudflare.com/containers/faq/
