# 05. Debate phương pháp (sạch): kết quả

Ngày: 2026-11-26. Orchestrator tổng hợp từ 3 vòng debate giữa Agent C (bảo vệ retrieval) và Agent D (bảo vệ hướng không dựa vào chunk retrieval). Cả hai bên viết **CONVERGED** ở vòng 3.
Biên bản đầy đủ có nguồn ở `docs/research/debate/{C,D}_round{1,2,3}.md`, code và số đo thô ở `experiments/C/` và `experiments/D/`.
Không agent nào đọc `04_method_debate.md` hay `C:\AI\RAG` trong quá trình debate.

## 1. Kết luận

Hai bên chốt một kiến trúc chung. Đường chính là của C, và D đóng góp các cơ chế dự phòng và kiểm chứng.

**Ingest** (Cron RSS Công báo → Queue → Container, tất định, không bắt buộc gọi LLM):
1. Parse docx/HTML thành cây Văn bản > Chương > Mục > Điều > Khoản > Điểm.
   - Hỗ trợ văn bản con (QĐ kèm Quy chế/Đề án).
   - Chú thích VBHN `[n]` gắn vào Điều chứa đánh dấu.
   - Lưu JSON vào R2.
2. Lưu vào D1 các bảng sau:
   - `documents`: danh mục, gồm số hiệu, loại, cơ quan, ngày ký, ngày hiệu lực, trích yếu, status.
   - `nodes`: Điều/Khoản, kèm dẫn chiếu nội văn bản và chú thích.
   - `relations`: các quan hệ sửa đổi/thay thế/bãi bỏ/hợp nhất trích bằng regex, có dòng nguồn và cờ `verified`.
   - FTS5 trên danh mục, tiêu đề Điều và thân Điều.
3. Vectorize: một vector cho mỗi Điều, có prefix "số hiệu + loại + trích yếu + tiêu đề Điều".
4. Thêm văn bản mới chỉ cần parse, embed các Điều của văn bản đó và upsert. Không có bước rebuild toàn cục.

**Query** (Worker):
1. Câu hỏi có số hiệu hoặc "Điều N": regex tra thẳng D1, không search, không gọi LLM để định tuyến.
2. Câu hỏi không có số hiệu: chạy FTS5 song song với dense cấp Điều (timeout embed khoảng 1 s).
   - Nếu độ tin cậy thấp: router LLM chọn trong top-30 danh mục (của D), hoặc hỏi lại người dùng.
3. Ngữ cảnh mặc định gồm top-5 Điều, các Điều được dẫn chiếu trong cùng văn bản, chú thích VBHN và header văn bản (trích yếu, căn cứ, khối "được sửa đổi bởi"). Khoảng 3,3k token/câu.
4. Chuyển sang **đọc nguyên văn bản** (của D, có prompt cache) khi:
   - văn bản ngắn;
   - câu hỏi ở mức văn bản ("hợp nhất những văn bản nào", "quy định những gì");
   - độ tin cậy retrieval thấp;
   - hoặc kiểm trích dẫn thất bại.
5. Gắn `relations` liên quan **dưới dạng cảnh báo hiệu lực**, kèm dòng nguồn, không tự động kết luận.
6. LLM trả JSON gồm answer, citations và quote.
   - Kiểm quote nguyên văn theo quy tắc cố định (của D).
   - Chuẩn hóa citation (của C).
   - Nếu sai thì gọi lại 1 lần.

**Loại bỏ, có số đo hoặc lý do:**

| Hướng | Lý do |
|---|---|
| GraphRAG kiểu LLM trích entity/community | **Đo thật** trên 10 văn bản/24 câu (C vòng 2): index p50 171 s/văn bản; ước tính đắt hơn dense 40–300×; thêm 1 văn bản làm đổi khoảng 40 community, tức khoảng 40 lần gọi LLM tóm tắt lại; 39% entity không gắn được về Điều nào; recall@5 cấp Điều 0,75, so với 1,00 của dense trên toàn kho. Nghi ngờ "khó mở rộng" của người dùng là đúng. Chỉ giữ đồ thị quan hệ pháp lý tường minh trích bằng regex. |
| JEPA | Là mục tiêu huấn luyện (LLM-JEPA arXiv 2509.14252), không phải hệ hỏi đáp. Không có text retriever JEPA nào có benchmark, OpenRouter không có model này. Không áp dụng. |
| Nhét toàn kho vào long-context / CAG | Kho khoảng 1,1M token (suy ra từ chi phí embed, đo thật) và đang tăng. Mỗi lần thêm văn bản lại mất cache. Lưu ý: "CAG theo **từng văn bản**" thì khả thi, và được giữ làm chế độ đọc nguyên văn bản. |
| KV-cache tự host | Cần GPU; Cloudflare Containers chỉ có CPU. Thay bằng prompt cache của provider (đo thật 10,2k/11,7k token cache hit). |
| Fine-tune/distill nạp kiến thức vào model (DSI) | Quên khi thêm văn bản mới (DSI++ arXiv 2212.09744), không trích được nguyên văn. |
| LLM duyệt mục lục (ToC) thay cho đọc | D tự đo: 17–18/22, kém hơn đọc nguyên văn bản (21/22). |
| Reranker qua API ở đường nóng | C đo: p50 2,15 s, không giúp ở câu có số hiệu. |
| BM25 + dense + RRF | C vòng 2: dense cấp Điều thắng cả BM25 và hybrid trên v2. FTS5 được giữ lại để chạy song song khi dense timeout và làm tầng 1 cho router. |

## 2. Số đo chính (đo thật trừ chỗ ghi ước tính)

Bộ v2 (68 câu: 41 no_doc_number, 27 validity), chấm bằng `scripts/eval/score.py` **sau khi orchestrator sửa bug `norm_part`**. Bug cũ: "Khoản 1, Điểm b" bị đọc thành "b"; đã thêm regression test.

| Pipeline | doc+Điều | doc+Điều+Khoản (any) | recall@5 Điều | Token vào/câu |
|---|---|---|---|---|
| D: router danh mục bằng LLM + đọc nguyên văn bản | 0,985 | 0,926 | 0,971 | khoảng 9,6k trung bình (p50 11,9k, p90 47,6k) |
| C: dense cấp Điều + LLM đọc top-5 | 0,985 | 0,941 (0,971 sau chuẩn hóa citation) | 0,985 | khoảng 2,1k |

- Cùng model sinh câu trả lời (`nvidia/nemotron-3-ultra-550b-a55b:free`). Cả hai đều **gộp nhiều câu/request**, vì vậy latency từ các lần chạy này không hợp lệ.
- Chênh lệch giữa hai bên khoảng 1 câu, nằm trong nhiễu của n=68.
- Câu khác nhau giữa hai bên (D vòng 3, n=11): D thắng 3, đều là văn bản dài. C thắng 7, trong đó 5 câu là D thiếu Khoản, lỗi sửa được bằng quy tắc cố định.
- Phân tích lỗi của C dẫn tới việc thêm "Điều dẫn chiếu + chú thích" vào ngữ cảnh: ngữ cảnh chứa đủ đoạn trích gold ở 68/68 câu (đo, 0 LLM), so với 67/68 khi đọc nguyên văn bản. Độ chính xác end-to-end 68/68 chỉ là **dự phóng**: mới chạy lại 4 câu, và quy tắc được chỉnh trên chính v2, nên có rủi ro overfit.
- Router danh mục bằng LLM: 41/41 ở kho thật. Khi kho lớn gấp 5 và 10 lần (danh mục giả gần trùng): 50/53 và 49/53. Nhưng token mỗi câu tăng từ 24k lên 113k rồi 223k, nên không mở rộng được nếu đọc cả danh mục. Bản 2 tầng (BM25 danh mục rồi LLM) đạt recall@10 52/53 ở ×1 và recall@30 51/53 ở ×10; bước LLM chọn chưa đo.
- Bảng `relations` regex:
  - Recall đo trên 27 câu validity: 50/51 số hiệu, 40/40 ngày, đủ dữ kiện cho 26/27 câu.
  - **Precision khoảng 55%** (kiểm tay 20 dòng): lẫn "cụm từ được thay thế" và sai chiều quan hệ. Vì vậy hiện chỉ dùng làm cảnh báo.
- Parse 108 file mất 2,9 s; BM25 index cả kho 0,8 s, query 5 ms; embed toàn kho 0,011 USD.
- Latency embed query qua OpenRouter đo trên máy dev: p50 3,35 s, p95 8 s. Đây là điểm yếu lớn nhất của đường dense, cần đo lại từ Cloudflare.
- **Ước tính** dựa trên mô hình latency fit từ 128 lời gọi trả phí ở vòng 1 (gemini-3.1-flash-lite):

  | | TTFT | Chi phí LLM/câu |
  |---|---|---|
  | C | khoảng 0,8–4,4 s | khoảng 0,0016 USD |
  | D | khoảng 3–7 s | khoảng 0,007 USD |

## 3. Tranh chấp đã được orchestrator kiểm chứng

1. **"Khoản: D 0,75 so với C 0,28" (D vòng 2):** không hợp lệ. Hai lỗi chồng lên nhau: so với BM25 trần của C chứ không phải pipeline thật, và bug của score.py. Chấm lại ở bảng §2.
2. **"D tụt điểm ở văn bản >40k vì phải dùng ToC" (C vòng 2):** sai. Ở v2, D đọc nguyên văn cả văn bản dài (tới khoảng 99k token) và đúng 33/33. C đã rút lại ở vòng 3.
3. **Bug `score.py`:** orchestrator đã xác nhận và sửa (`norm_part` lấy nhãn đầu tiên), thêm assert vào `test_score.py`, test đã qua.

## 4. Còn mở, cần đo trước khi chốt tham số

- **Ngưỡng chuyển sang đọc nguyên văn bản** và tỉ lệ câu kích hoạt: cần một tập câu hỏi giữ lại, không dùng v2 để chỉnh, chạy **từng câu một** bằng model trả phí và đo TTFT.
- Latency thật của D1 FTS5, Vectorize và embedding khi gọi từ Worker. Cân nhắc embedding chạy ở edge thay cho OpenRouter.
- Precision của `relations`: phải tăng từ 55% trước khi dùng để tự đánh dấu "hết hiệu lực".
- Bước LLM chọn trong router 2 tầng.
- Bộ eval chỉ phủ 33/108 file, và các câu v2 có từ khóa khá đặc thù, nên dễ cho cả hai hướng. Cần thêm câu mơ hồ, câu cần tổng hợp liên văn bản, và câu về bảng/phụ lục.

## 5. Ghi chú quy trình

- Mỗi vòng có thí nghiệm chạy thật. Riêng vòng 1, cả hai bên đều tự chạy thí nghiệm dù chưa bắt buộc.
- Credit OpenRouter trả phí gần hết (còn khoảng 0,07 USD), nên từ vòng 2 hai bên dùng model free. Quota free bị chặn ở khoảng 50 request/ngày, dẫn tới việc gộp câu và latency không hợp lệ.
- Tổng chi phí trả phí: vòng 1 khoảng 0,4 USD (C 0,111, D khoảng 0,29); vòng 2–3 dưới 0,001 USD.

## 6. Nguồn chính

Đầy đủ ở mục "Nguồn" của từng file trong `docs/research/debate/`. Tiêu biểu:
- SAT-Graph RAG (đồ thị pháp lý tất định): https://arxiv.org/abs/2505.00039
- GraphRAG: https://arxiv.org/abs/2404.16130
- LightRAG: https://arxiv.org/abs/2410.05779
- RAG vs GraphRAG: https://arxiv.org/abs/2502.11371
- GraphRAG-Bench: https://arxiv.org/abs/2506.05690
- LLM-JEPA: https://arxiv.org/abs/2509.14252
- LaRA (RAG vs long-context): https://arxiv.org/abs/2502.09977
- NoLiMa: https://arxiv.org/abs/2502.05167
- CAG: https://arxiv.org/abs/2412.15605
- DSI++: https://arxiv.org/abs/2212.09744
- BrowseComp-Plus: https://arxiv.org/abs/2508.06600
- Pi-Serini: https://arxiv.org/abs/2605.10848
- Vietnamese Legal IR: https://arxiv.org/abs/2409.13699
- VN-MTEB: https://arxiv.org/abs/2507.21500
- Cloudflare D1 FTS5: https://developers.cloudflare.com/d1/reference/sql-statements
- Cloudflare Vectorize limits: https://developers.cloudflare.com/vectorize/platform/limits

## 6b. Thử bộ câu hỏi khó (sơ bộ, chưa đủ câu)

- **Bộ câu hỏi:** `data/eval/legal_benchmark_complex.jsonl`, 31 câu, do agent E viết độc lập, không xem code của C và D.
- **Cách chạy:** cả hai pipeline chạy nguyên trạng, chỉ đọc câu hỏi, cùng dùng model `nemotron-3-ultra:free`.
- **Hết quota:** quota free hết giữa chừng. C chạy được 25 câu, D chạy được 24 câu, và chỉ có 18 câu cả hai cùng chạy.
- **Chấm chung:** orchestrator chấm trên 18 câu chung bằng `score.py`.

| Nhóm (n) | Điều cov C / D | Khoản cov C / D |
|---|---|---|
| multi_hop (6) | 1,00 / 0,78 | 0,89 / 0,67 |
| paraphrase (4) | 1,00 / 1,00 | 1,00 / 0,75 |
| multi_doc (3) | 0,58 / 0,58 | 0,28 / 0,58 |
| validity_reasoning (2) | 0,58 / 0,58 | 0,58 / 0,58 |
| table_appendix (3) | 0 / 0 | 0 / 0 |
| ALL (18) | 0,72 / 0,64 | 0,63 / 0,55 |

- Cả hai trích đúng văn bản ở 18/18 câu.
- table_appendix được 0 vì lệch quy ước nhãn: gold ghi "Điều 1", còn hệ thống ghi "Phụ lục I, STT 4". Cả hai agent báo nội dung câu trả lời đúng, nhưng chưa có judge kiểm chứng. Cần thống nhất cách trích dẫn phụ lục: lưu node "Phụ lục" trong cây, và score chấp nhận trích dẫn đó.
- C có 2 lỗi retrieval thật ở câu multi_doc: văn bản sửa đổi không được lấy vào, và mục nằm sâu trong Chiến lược dài bị lọt khỏi top-5.
  - Đây là bằng chứng ủng hộ nhánh đọc nguyên văn bản hoặc mở rộng ngữ cảnh khi câu hỏi liên quan nhiều văn bản.
- D từ chối đúng 4/4 câu unanswerable. C chưa chạy được các câu unanswerable.
- Mẫu nhỏ (n=18), nên các chênh lệch giữa C và D trong bảng trên chưa có ý nghĩa thống kê.

## 7. So sánh với 04 (baseline cũ)

Mục này được viết sau khi 05 đã chốt và orchestrator mới đọc `04_method_debate.md`. 04 bị nhiễm context dự án cũ và chỉ dựa trên ước tính; 05 làm độc lập và có số đo.

**Giống nhau.** Hai debate độc lập đi tới cùng một lõi, nên kết luận này đáng tin hơn:
- Đi theo cấu trúc trước: cây Điều/Khoản, chunk = 1 Điều có prefix ngữ cảnh.
- Regex số hiệu đi thẳng tới văn bản.
- Đồ thị quan hệ pháp lý trích bằng regex, theo hướng SAT-Graph RAG.
- Validator kiểm trích dẫn.
- Ingest tăng dần, không rebuild toàn cục.
- Loại GraphRAG kiểu LLM, CAG/KV-cache tự host, JEPA và fine-tune ở v1.

**Khác nhau:**

| Điểm | 04 (baseline) | 05 (sạch) | Đánh giá |
|---|---|---|---|
| Store | Neon Postgres (pgvector + `lakebase_text` BM25) nằm ngoài Cloudflare | D1 + FTS5 + Vectorize, thuần Cloudflare | 05 khớp ràng buộc "deploy Cloudflare" hơn. Cả hai chưa đo latency trên hạ tầng thật. |
| Truy hồi khi không có số hiệu | BM25 + dense + RRF, reranker bật bằng flag | Dense cấp Điều là chính, FTS5 chạy song song dự phòng; bỏ RRF và reranker | 05 có số đo (dense thắng hybrid trên v2, reranker +2,15 s). 04 chỉ suy luận. |
| Ngữ cảnh | top-8; nguyên văn bản nếu ≤8k token (chỉ khi câu hỏi nêu văn bản) | top-5 + Điều dẫn chiếu + chú thích VBHN + header; nguyên văn bản là fallback rộng hơn | 05 đo được độ đủ ngữ cảnh 68/68. Phần "Điều dẫn chiếu" là thứ 04 không có. |
| Router danh mục bằng LLM | Không có | Có, làm dự phòng trên top-30 | Mới ở 05. |
| Hiệu lực/phiên bản | Đầy đủ: `valid_from/valid_to/superseded_by`, as_of; VBHN chỉ để hiển thị, trích dẫn trỏ văn bản gốc; LLM trích các câu regex hụt | `relations` regex chỉ để cảnh báo, vì precision đo được khoảng 55% | 04 có thiết kế đích tốt hơn. 05 cho thấy regex chưa đủ chính xác để làm thiết kế đó ngay. **Nên lấy mô hình phiên bản và quy tắc VBHN của 04**, kèm bước LLM/duyệt tay để nâng precision. |
| Cache câu trả lời | Có, invalidate theo điều khoản bị sửa | Không đề cập | **Nên lấy từ 04.** |
| Latency | Mục tiêu TTFT <1 s (ước tính) | Embed qua OpenRouter đo được p50 3,35 s / p95 8 s; TTFT ước tính 0,8–4,4 s | 05 lộ rủi ro mà 04 không thấy: embedding API là nút cổ chai. |
| Bằng chứng | Toàn ước tính, eval cũ không đo được phần khó | Có eval v2 68 câu, thí nghiệm GraphRAG thật, đo router khi kho ×10 | 05 mạnh hơn rõ. |

**Kết luận so sánh:** dùng 05 làm khung kiến trúc, và bổ sung từ 04 ba thứ: mô hình phiên bản `valid_from/valid_to` với as_of, quy tắc "VBHN chỉ để hiển thị, trích dẫn trỏ văn bản gốc", và cache câu trả lời có invalidate theo điều khoản.
