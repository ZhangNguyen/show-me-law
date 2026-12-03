# Debate vòng 1 – Agent D: hướng KHÔNG dựa vào chunk retrieval

Ngày: 2026-11-26. Code thí nghiệm: `C:\AI\LegalRAG\experiments\D\nav.py`; kết quả thô: `C:\AI\LegalRAG\experiments\D\out_*.jsonl`.

## 1. Luận điểm

Văn bản pháp luật tự có chỉ mục: số hiệu, trích yếu, rồi cây Chương > Mục > Điều > Khoản > Điểm. Thứ người dùng cần là một **đơn vị pháp lý đúng**: văn bản X, Điều N, Khoản M, bản còn hiệu lực. Vì vậy đơn vị truy cập phải là **văn bản và Điều**. Nó được chọn theo **cấu trúc và quan hệ pháp lý tường minh**, không theo độ giống embedding của những chunk bị cắt ra.

1. **Tìm văn bản là bài toán tra cứu, không phải bài toán ngữ nghĩa.** 24/25 câu của bộ eval nêu thẳng số hiệu. Một regex chuẩn hóa giải quyết ngay, không tốn LLM (đo thật: doc_hit 25/25). Câu không có số hiệu thì cho LLM đọc **danh mục văn bản**, mỗi văn bản một dòng: 108 dòng ≈ 11,7k token, có prompt cache. Hướng này chọn đúng ở câu duy nhất cần nó (basic_009). Phải kiểm thêm trên v2.
2. **Khi đã biết văn bản, đọc nguyên văn bản tốt hơn đọc chunk.** Median văn bản là 18,7k ký tự, p75 là 40,7k (đo thật). Phần lớn văn bản vừa context của model rẻ. LaRA (ICML 2025) cho thấy ở mức ≤32k, long-context trung bình hơn RAG 2,4 điểm, còn ở 128k thì RAG hơn. Ngưỡng của ta nằm đúng vùng long-context thắng. Đo thật trên bộ 25 câu: đọc nguyên văn bản cho 21/22 trích Điều đúng, judge 0,98.
3. **Chunking phá đúng những thứ pháp luật cần.** 13/108 file có Điều trùng số (QĐ + Quy định kèm theo), xem 01 §3. Điều dài tới 100k ký tự. VBHN có chú thích [n] sửa đổi. Văn bản sửa đổi chứa "Điều N" trích dẫn. Chunk mất ngữ cảnh cha, và embedding không phân biệt được 30 QĐ-UBND na ná nhau giữa các tỉnh, hay VBHN với bản gốc.
4. **Đúng hiệu lực là bài toán đồ thị quan hệ tường minh,** không phải bài toán similarity. Các cạnh "sửa đổi / thay thế / bãi bỏ / hợp nhất / căn cứ" trích được bằng regex: 93/108 file có cụm này (01 §6). Đây là bảng quan hệ trong D1, không cần GraphRAG.
5. **Cập nhật tăng dần là tầm thường.** Văn bản mới = parse + 1 dòng danh mục + N dòng mục lục + vài cạnh quan hệ. Không re-embed, không rebuild index, không bị khóa vào một embedding model (đổi model embed thì phải embed lại toàn kho). Đo thật: parse cả 108 file mất 2,9 s trên CPU laptop.
6. **Trích dẫn kiểm chứng được một cách tất định.** Model trả `quote` nguyên văn cùng (số hiệu, Điều). Worker kiểm tra quote là substring của văn bản và Điều có tồn tại. Đo thật: 25/25 quote khớp nguyên văn với Gemini 3.1 Flash Lite.

## 2. Kiến trúc đề xuất: "Danh mục → Văn bản → Điều" (DNA: document-native answering)

**Ingest (tất định, không cần LLM; Container; mỗi lần một văn bản):**
- docx/HTML → cây cấu trúc (Chương/Mục/Điều/Khoản/Điểm, Phụ lục, văn bản con có id riêng) → JSON trong R2.
- Bảng `documents` trong D1: so_hieu chuẩn hóa, loại, cơ quan, ngày ban hành/hiệu lực, trích yếu, status, superseded_by, vbhn_of.
- Bảng `nodes`: doc, node_id, path, heading, lead (140 ký tự đầu), span.
- Bảng `relations`: src, type ∈ {amends, replaces, repeals, consolidates, based_on, continues}, dst, scope (Khoản/Điều). Lấy từ "Căn cứ", Điều hiệu lực và footnote VBHN.
- Bảng FTS5 (D1 hỗ trợ FTS5) **chỉ trên trường cấp văn bản và tiêu đề Điều**: trích yếu, heading, lead. Đây là router cấp văn bản, không phải index chunk thân văn bản.
- Tùy chọn: 1 lần gọi LLM/văn bản lúc ingest để sinh tóm tắt 3–5 dòng + lĩnh vực cho danh mục (ước tính ≈ $0,002/văn bản).

**Query (Worker → OpenRouter):**
0. Regex số hiệu, tên luật, "Điều N" → doc/node trực tiếp. 0 LLM, vài ms.
1. Không có số hiệu: LLM chọn ≤2 văn bản từ danh mục.
   - ≤ ~500 văn bản: đưa nguyên danh mục, đặt làm prefix cố định để ăn prompt cache.
   - Lớn hơn: lọc metadata/FTS5 trên danh mục xuống top-50, rồi LLM chọn.
2. Hiệu lực: tra `relations`. Nếu văn bản bị thay thế thì chuyển sang bản thay thế. Nếu có VBHN thì ưu tiên VBHN. Đính kèm cảnh báo "Điều này đã được sửa đổi bởi …".
3. Đọc:
   - Văn bản ≤ ngưỡng T (đề xuất 40k ký tự, khoảng 75% kho): đưa **nguyên văn bản** (CAG qua prompt cache của provider).
   - Văn bản lớn hơn: mục lục + lead → LLM chọn node → đọc node, cộng các Điều được dẫn chiếu "theo quy định tại Điều X" (mở rộng 1 bước qua quan hệ).
4. Trả JSON {answer, citations[so_hieu, Điều, Khoản], quote}. Worker kiểm tra quote và citation tất định. Sai thì gọi lại 1 lần, hoặc gắn cờ cho người dùng.
5. Stream câu trả lời.

**Phát hiện văn bản mới:** Cron → RSS Công báo → Queue → Container parse → R2/D1 upsert → cập nhật `relations`, đánh dấu văn bản bị thay thế → thông báo (giống 03 §3). Không có bước "rebuild index".

## 3. Thí nghiệm vòng 1 (ĐO THẬT)

Thiết lập: 25 câu trong `legal_benchmark_25.jsonl`, model `google/gemini-3.1-flash-lite` qua OpenRouter, temperature 0, chạy song song 5 luồng từ máy dev. Latency là wall-clock end-to-end trên mạng nhà, chưa phải Cloudflare. Judge dùng cùng model (0/0,5/1), có nhiễu. Bộ eval nhỏ, nên ±1 câu là ±4 điểm.

| Biến thể | Số lần gọi LLM | doc_hit | Trích Điều đúng | quote nguyên văn | judge TB | Wall p50 / max | Token vào/câu p50 | Chi phí/câu |
|---|---|---|---|---|---|---|---|---|
| `full`: đọc nguyên văn bản | 1 (+1 khi cần danh mục) | 25/25 | **21/22** | 25/25 | **0,98** | **4,1 s** / 7,8 s | 12,5k | $0,0034 |
| `toc`: mục lục (chỉ tiêu đề) → chọn node → đọc | 2 | 25/25 | 18/22 | 25/25 | 0,94 | 5,3 s / 8,3 s | 2,0k | $0,0009 |
| `tocl`: mục lục + lead 140 ký tự | 2 | 25/25 | 17/22 | 25/25 | 0,90 | 4,9 s / 8,6 s | 2,4k | $0,0011 |

Chi tiết đo được:
- **Router danh mục (basic_009, không có số hiệu):** chọn đúng `423/QĐ-BVHTTDL` cả 3 lần. Input 11.723 token, trong đó 10.212 token được **cache tự động** ở lần chạy sau. Chi phí $0,00065 khi cache hit, $0,0030 khi chưa cache. Mất 1,8–3,5 s.
- **Latency theo bước (p50):** chọn node từ mục lục 2,1 s; trả lời 2,6–4,0 s.
- **Chỗ ToC thua full-doc:** chọn nhầm node ở basic_001/006 (toc), basic_007/009 và medium_025 (tocl). Đây là lỗi điều hướng thật. **Tôi nhận điểm này:** cho phép đọc nguyên văn bản thì chính xác hơn, nên kiến trúc mặc định là đọc nguyên văn bản. ToC chỉ dùng cho văn bản quá ngưỡng.
- **2/22 "miss" Điều là do quy ước nhãn eval** (medium_019, medium_021). Đề án/Chiến lược kèm theo QĐ-TTg được gắn nhãn "Điều 1 Khoản 2", còn model trích theo cấu trúc nội bộ của đề án ("II. Mục tiêu… khoản 2"). score.py nên chấp nhận cả hai cách gắn nhãn.
- **Thử Claude Haiku 5.5: kết quả KHÔNG hợp lệ.** Model tiêu 500+ token suy luận ẩn nên chạm `max_tokens` 900, JSON bị cắt (judge 0,24 là lỗi harness, không phải lỗi phương pháp). Có một số đo được: **cùng văn bản, tokenizer Claude tốn ≈1,9× token tiếng Việt so với Gemini** (23,6k so với 12,3k token vào/câu). Điều này quan trọng cho chi phí của mọi hướng long-context.
- Kích thước đo được: 108 văn bản, 3,36M ký tự. p50 18,7k, p75 40,7k, p90 76,0k ký tự. 28 văn bản > 40k, 7 văn bản > 100k. Mục lục: median 0,7k ký tự/văn bản, max 12,3k. Tổng 1.676 node L1. Danh mục 108 văn bản = 19,5k ký tự.
- Chi phí OpenRouter vòng 1: ≈ **$0,26–0,29**, gồm cả lần chạy hỏng và Haiku. Con số lấy từ `usage` trong response cộng với `usage_daily` của key.
- ⚠️ **Tài khoản OpenRouter chỉ còn ≈ $0,14 credit** (`/api/v1/credits`: total_credits 5, total_usage 4,86). Key có limit $10/tuần nhưng credit thật sắp hết. Ngân sách "$3/vòng" hiện không khả dụng cho cả D lẫn C.

## 4. Phản biện dự kiến từ C và trả lời

| C sẽ nói | Trả lời |
|---|---|
| "Đọc nguyên văn bản tốn token gấp ~6 lần chunk RAG." | Đúng về token: 12,5k so với ~2k. Nhưng chi phí tuyệt đối đo được là $0,0034/câu, tức $3,4 cho 1.000 câu. Prompt cache của provider (đọc cache = 0,1× giá input với Gemini 3.x theo bảng giá OpenRouter) làm văn bản "nóng" rẻ gấp ~10 lần. Chế độ ToC chỉ $0,001/câu. Trả thêm ~$0,002/câu để được thêm 3/22 trích dẫn đúng trong miền pháp lý là đáng. |
| "Nhiều bước LLM tuần tự thì chậm." | Mặc định chỉ 1 lần gọi (số hiệu → đọc văn bản), p50 4,1 s end-to-end, chưa stream. Pipeline RAG cũng cần embed query + vector search + rerank + 1 lần gọi LLM. Router danh mục chỉ chạy khi không có số hiệu (+1,8–3,5 s). Sẽ đo TTFT ở vòng 2. |
| "Không mở rộng được lên 10k+ văn bản." | Phần phải mở rộng là **router cấp văn bản**, không phải bước đọc. Danh mục nằm trong D1 + FTS5 trên trích yếu/tiêu đề Điều (1 dòng/văn bản, ~1.676 dòng/108 văn bản). Lọc metadata (loại, cơ quan, năm, lĩnh vực) + FTS → top-50 → LLM chọn. Tôi thừa nhận đây là một bước tra cứu từ vựng, nhưng trên các trường có cấu trúc, ít và ổn định, không phải trên hàng chục nghìn chunk thân văn bản. Pi-Serini (2605.10848) và Direct Corpus Interaction (2605.05242) cho thấy agent + công cụ tra cứu đơn giản không cần embedding vẫn ngang hoặc hơn dense retriever. |
| "Long-context giảm mạnh khi câu hỏi không trùng chữ với văn bản (NoLiMa)." | NoLiMa (2502.05167): 10/12 model còn ≤50% hiệu năng ở 32k. Vì vậy ngưỡng T ≈ 40k ký tự (≈ 15k token, ước tính) và văn bản lớn hơn đi chế độ ToC. Thực đo ≤23k token cho 21/22 đúng. Vòng 2 sẽ đo riêng nhóm văn bản >40k. |
| "Agentic search thua semantic search (Deep Agentic Search, 2608.01507: 46,2% so với 65,2%)." | Lỗi ở đó chủ yếu nằm ở bàn giao planner→subagent trên code repo, vốn không có mục lục. Thiết kế của tôi không có multi-agent handoff. Văn bản luật có cấu trúc tường minh, và chính số đo của tôi cho thấy ToC-nav yếu hơn đọc nguyên văn bản, nên tôi không đặt cược vào điều hướng nhiều bước. |
| "Câu hỏi đa văn bản, hiệu lực, sửa đổi (bộ v2) sẽ phá router." | Đó là chỗ chunk RAG yếu nhất: top-k chunk không biết văn bản nào đã bị thay thế. Hướng của tôi giải bằng bảng `relations` tất định rồi đọc cả bản gốc lẫn bản sửa đổi. Chưa đo, vòng 2 sẽ đo trên v2. |

## 5. GraphRAG

- **Microsoft GraphRAG** (2404.16130): LLM trích entity/quan hệ cho từng chunk, rồi gom cộng đồng và tóm tắt. Index đắt, và cộng đồng/tóm tắt phải tính lại khi kho đổi. Chính Microsoft phải ra LazyGraphRAG với chi phí index "bằng vector RAG, bằng 0,1% GraphRAG đầy đủ". Kết luận: không hợp với kho tăng hằng ngày.
- **LightRAG** (2410.05779): cập nhật tăng dần bằng hợp (union) đồ thị con của tài liệu mới. Tăng dần được, nhưng mỗi văn bản vẫn tốn LLM trích entity, entity resolution trôi dần theo thời gian, và vẫn truy cập theo chunk.
- **Bằng chứng so sánh:** Han et al. (2502.11371): GraphRAG tốn chi phí xây, độ trễ truy vấn và lưu trữ cao hơn; có lợi cho multi-hop/tóm tắt toàn kho. Xiang et al. (2506.05690, ICLR 2026): GraphRAG thường thua RAG thường ở fact retrieval, mà phần lớn câu hỏi pháp luật là tra cứu sự kiện/quy định.
- **Kết luận của D:** thứ đáng dùng là **đồ thị pháp lý tường minh** (sửa đổi/thay thế/bãi bỏ/hợp nhất/căn cứ/dẫn chiếu Điều). Đồ thị này trích tất định bằng regex và footnote VBHN, thêm cạnh khi có văn bản mới, chính xác và gần như miễn phí. Bác bỏ GraphRAG theo kiểu LLM-entity/community. Người dùng nghi nó khó mở rộng là đúng.

## 6. JEPA

LLM-JEPA (Huang, LeCun, Balestriero, 2509.14252, ICLR 2026) là **mục tiêu huấn luyện**: thêm loss dự đoán embedding giữa hai "view" (ví dụ mô tả NL ↔ code/SQL) vào next-token loss. Bài báo đánh giá trên NL-RX, GSM8K, Spider, RottenTomatoes. Không có hệ hỏi đáp trên kho văn bản, không có cơ chế thêm tài liệu mới, không có trích dẫn.

Muốn dùng thì phải tự huấn luyện model trên GPU, nằm ngoài Cloudflare. Ứng dụng khả dĩ duy nhất là huấn luyện encoder câu hỏi ↔ Điều, mà thứ đó lại chính là retrieval embedding (phía C), và không có bằng chứng nó hơn embedding API hiện có trên tiếng Việt pháp lý.

**Kết luận: không đáng cho sản phẩm. Ghi nhận như hướng nghiên cứu.** (Chưa xác minh VL-JEPA/V-JEPA 2 vì không liên quan văn bản.)

## 7. Các hướng "không chunk" khác đã cân nhắc

| Hướng | Đánh giá | Quyết định |
|---|---|---|
| Fine-tune nạp kiến thức vào trọng số / generative retrieval (DSI) | DSI++ (2212.09744): thêm tài liệu mới gây quên nghiêm trọng, phải rehearsal/retrain. Mâu thuẫn trực tiếp với cập nhật hằng ngày và "đúng bản còn hiệu lực". | Bác bỏ |
| Distill **kỹ năng** (đọc văn bản luật VN, chọn Điều, định dạng trích dẫn) sang model nhỏ | Hợp lý khi lưu lượng lớn. Dữ liệu là trace của model lớn trên chính pipeline này. Kiến thức vẫn nằm ngoài model. | Giai đoạn sau, chỉ khi chi phí API thành vấn đề |
| KV-cache tự host (CAG 2412.15605, TurboRAG 2410.07590, KVLink, CacheBlend 2405.16444) | Cần GPU tự host. Cloudflare Containers chỉ có CPU, tối đa 4 vCPU (02). Lợi ích TTFT 8–10× là có thật, nhưng ngoài hạ tầng cho phép. | Thay bằng **prompt cache của provider**: Gemini/Claude/OpenAI qua OpenRouter, đo thật cache_hit 10.212 token. Đây là "CAG theo văn bản" khả thi trên hạ tầng này. |
| Agent duyệt cây kiểu PageIndex (VectifyAI; tuyên bố 98,7% FinanceBench, chưa kiểm chứng) / DeepRead (2602.05014) / DocFS (2611.12957) | Ý tưởng đúng: dùng cấu trúc làm chỉ mục. Số đo của tôi cho thấy với văn bản ngắn, đọc nguyên văn bản tốt hơn duyệt cây. | Dùng làm chế độ cho văn bản dài |

## 8. Latency, chi phí, build lại tăng dần trên Cloudflare

| Hạng mục | Giá trị | Nguồn |
|---|---|---|
| Parse + dựng cây 108 docx | 2,9 s tổng (laptop, Python stdlib) | đo thật |
| Thêm 1 văn bản mới | parse ~30 ms + ghi R2/D1. Không re-embed, không rebuild. Danh mục prefix đổi nên cache nguội 1 lần | parse: đo thật (2,9 s/108). Ghi D1/R2: ước tính |
| Build lại toàn kho (đổi parser) | O(phút) CPU, $0 LLM. Nếu có tóm tắt LLM/văn bản: ≈ $0,2 cho 108 văn bản | ước tính |
| Query có số hiệu | 1 lần gọi, p50 4,1 s wall (chưa stream), $0,0034 | đo thật (máy dev) |
| Query không số hiệu | +1 lần gọi router 1,8–3,5 s, $0,0007 khi cache hit | đo thật (n=1 câu × 3 lần chạy) |
| 1.000 câu/ngày | ≈ $3,4/ngày (full) hoặc ≈ $1/ngày (ToC), chưa tính cache | ước tính từ số đo/câu |
| Worker CPU | regex + D1 lookup + verify quote: ms | ước tính |
| Container | chỉ dùng lúc ingest, không nằm trên đường query | thiết kế |

So với chunk RAG: không cần vector DB/Vectorize, không cần embedding lúc ingest, không có job "re-index" và không có rủi ro lệch phiên bản embedding.

## 9. Đo thật vs ước tính

**Đo thật** (trên `data/raw` + `legal_benchmark_25.jsonl`, `experiments/D/out_*.jsonl`):
- doc_hit, trích Điều, quote nguyên văn, judge, wall-clock, token, chi phí/câu của 3 biến thể với Gemini 3.1 Flash Lite.
- Số token cache-hit của router danh mục.
- Kích thước văn bản và mục lục.
- Thời gian parse.
- Hệ số token Claude/Gemini ≈1,9× trên tiếng Việt.
- Credit OpenRouter còn lại.

**Ước tính / chưa kiểm:**
- Quy đổi ký tự→token cho ngưỡng T.
- Chi phí ở 1.000 câu/ngày.
- Latency khi chạy từ Worker Cloudflare.
- Router ở quy mô >500 văn bản.
- Độ chính xác trên câu không nêu số hiệu và câu hiệu lực/sửa đổi (chờ v2).
- Chất lượng trích `relations` bằng regex.

**Số liệu từ paper** chưa tự kiểm: LaRA, NoLiMa, Pi-Serini, DCI, Deep Agentic Search, GraphRAG cost, PageIndex 98,7%.

**Không hợp lệ:** kết quả Claude Haiku 5.5 (lỗi `max_tokens` của harness).

## 10. Kế hoạch vòng 2

1. Chạy `full` + router danh mục + hiệu lực qua `relations` trên `legal_benchmark_v2.jsonl` bằng `scripts/eval/score.py`. Cùng model với C để so sánh công bằng.
2. Đo riêng nhóm văn bản > 40k ký tự (full so với ToC) để chốt ngưỡng T.
3. Đo TTFT có stream.
4. Cần orchestrator xử lý credit OpenRouter (còn ~$0,14), nếu không vòng 2 chỉ chạy được ~40 câu ở chế độ full.

## Nguồn
- LaRA, RAG vs long-context (ICML 2025): https://arxiv.org/abs/2502.09977
- NoLiMa (ICML 2025): https://arxiv.org/abs/2502.05167
- Don't Do RAG / CAG (WWW 2025): https://arxiv.org/abs/2412.15605
- TurboRAG: https://arxiv.org/abs/2410.07590 · CacheBlend: https://arxiv.org/abs/2405.16444 · FusionRAG: https://arxiv.org/abs/2601.12904
- Pi-Serini, BM25 agentic search (2026): https://arxiv.org/abs/2605.10848
- Direct Corpus Interaction (2026): https://arxiv.org/abs/2605.05242
- Is Grep All You Need? (2026): https://arxiv.org/abs/2605.15184
- Deep Agentic Search for code QA (2026, bằng chứng ngược): https://arxiv.org/abs/2608.01507
- DeepRead, structure-aware agentic search: https://arxiv.org/abs/2602.05014 · DocFS: https://arxiv.org/abs/2611.12957
- PageIndex (VectifyAI): https://github.com/VectifyAI/PageIndex
- GraphRAG: https://arxiv.org/abs/2404.16130 · LightRAG: https://arxiv.org/abs/2410.05779 · LazyGraphRAG: https://www.microsoft.com/en-us/research/blog/lazygraphrag-setting-a-new-standard-for-quality-and-cost/
- RAG vs GraphRAG: https://arxiv.org/abs/2502.11371 · When to use Graphs in RAG: https://arxiv.org/abs/2506.05690
- LLM-JEPA: https://arxiv.org/abs/2509.14252
- DSI++: https://arxiv.org/abs/2212.09744
- VLQA (Vietnamese legal QA): https://arxiv.org/abs/2507.19995 · VLegal-Bench: https://arxiv.org/abs/2512.14554
- OpenRouter prompt caching: https://openrouter.ai/docs/guides/best-practices/prompt-caching
- Cloudflare D1 FTS5: https://developers.cloudflare.com/d1/reference/sql-statements
