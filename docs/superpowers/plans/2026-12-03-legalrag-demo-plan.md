# LegalRAG: plan build bản demo (gói Free)

Ngày 2026-12-03. Spec: `docs/superpowers/specs/2026-11-30-legalrag-design.md` (§4b chế độ demo). Trạng thái: **chưa bắt đầu viết code app**.

## Nguyên tắc
- Code đã đo (`experiments/H`, `experiments/D6/final`) là chuẩn. Port đúng hành vi trước, cải tiến sau.
- Việc gì tính được lúc ingest thì không tính trong Worker (hạn 10 ms CPU).
- Mỗi mốc có phép kiểm; chưa qua thì không sang mốc sau. Số đo mới ghi vào `docs/research/RESULTS_LOG.md`.
- Mỗi mốc ít nhất một commit.

## Cấu trúc thư mục
```
ingest/     Python: docx -> seed.sql + vectors.ndjson
worker/     TypeScript: src/{retrieve,context,gate,verify,generate,index}.ts, test/
web/        trang tĩnh do Worker phục vụ
spike/      giữ để tham khảo, không phát triển tiếp
```

## M1. Ingest local
1. `ingest/build.py`: dùng lại `f_tree.parse`, `parse_doc`, `make_slices` (chép vào `ingest/`, bỏ đường dẫn cứng `C:\...`).
2. Schema D1 theo spec §6: `documents, nodes, chunks, slices, chunks_fts, slices_fts, links`.
3. Tính sẵn: nguyên văn và độ dài mỗi văn bản; bản "flat" của mỗi node (cho verify); dẫn chiếu giữa văn bản và giữa Điều; Điều ban hành/hiệu lực; chú thích VBHN; thao tác sửa đổi; tỉnh của văn bản địa phương; bảng từ vựng (cho cổng anchor).
4. Vector: dùng lại `data/index/bge-m3/` cho 108 văn bản. Văn bản mới thì embed bằng Workers AI.
5. Chạy lại được: văn bản không đổi `content_hash` thì bỏ qua.

**Kiểm:** 108 văn bản, 2.060 chunk khớp sha1 với `meta.jsonl`, 7.749 slice; nạp thêm 1 văn bản không phải nạp lại kho.

## M2. Chốt BM25 trên FTS5 (0 LLM, chạy local)
1. Thay `E.BM25` trong bản sao `h_core` bằng SQLite FTS5, đo bằng `experiments/H2/ctxsuff.py` trên dev.
2. So 3 phương án: (a) `unicode61`; (b) thêm cột cặp âm tiết `a_b`; (c) mốc BM25 Python.
3. Embedding câu hỏi bge-m3 như `final_core.qembed_bge` (cần Ollama trên máy dev).

**Kiểm:** chọn phương án không mất câu đủ ngữ cảnh nào so với (c). Nếu cả hai đều mất, báo người dùng kèm số.

**Kết quả (2026-12-03):** chọn (b): FTS5 một cột chứa âm tiết + cặp âm tiết, `tokenize="unicode61 remove_diacritics 0 tokenchars '_'"`. Đủ ngữ cảnh lượt 1 482/553 so với mốc 485 (FTS5 mặc định 472). Đo bằng `experiments/M2/fts_eval.py` trên 601 câu; chưa chạy trên D1 thật. M3: Worker phải tách câu hỏi giống `ingest/chunking.toks`.

## M3. Port truy hồi sang TypeScript
1. Sinh test vector từ Python: `{question, qv, s1, sel, blocks[(ref, sha1(text))], gate}` cho bộ dev.
2. Port theo thứ tự, mỗi bước có test: số hiệu, RRF + chọn văn bản (kể cả văn bản liên kết), ghép ngữ cảnh, slice, cổng từ chối.
3. Deploy, đo CPU và độ trễ như spike, tách riêng thời gian Vectorize và D1.

**Kiểm:** `sel`, `blocks`, `gate` khớp test vector; câu lệch phải giải thích được (khác BM25 theo M2). CPU p95 ≤ 8 ms.

## M4. Sinh câu trả lời
Cần người dùng: nạp OpenRouter; tự chạy `npx wrangler secret put OPENROUTER_API_KEY`.
1. Prompt v2 (500 từ), gọi `openai/gpt-6-luna` effort low, stream.
2. Verify v3, nhãn lấy từ node; P2; lượt 2; gate Jev (τ 0,6, timeout 3 s).
3. Trần chi tiêu theo ngày (`spend_daily`) làm **ngay từ lần gọi LLM đầu**, kèm giới hạn tín dụng trên OpenRouter.
4. Đo S4 (luna OpenRouter so codex, 40 câu dev), S6 (Jev), S7 (đầu-cuối, CPU khi có lượt 2).

**Kiểm:** 100% quote hiển thị khớp nguyên văn; Perf chênh codex không quá 2SE; p95 đầu-cuối ≤ 10 s; CPU trong hạn. Vượt CPU thì tắt bớt hoặc trả gói Paid.

**Ghi chú 2026-12-03:** người dùng đổi model sinh sang DeepSeek cho rẻ: mặc định `deepseek/deepseek-v4-flash-0731` (biến `GEN_MODEL`; V4.1 Flash không rẻ hơn Luna). Chất lượng DeepSeek trên pipeline này CHƯA đo; `worker/measure.mjs` đo cạnh Luna trên 40 câu dev. Chưa làm: embed quá 1 s thì chỉ dùng FTS (spec §5).

**Kết quả đo 2026-12-04:** DeepSeek đắt và chậm hơn Luna trên pipeline này (xem RESULTS_LOG) nên mặc định quay về `openai/gpt-6-luna`. Gói Free cắt 3/40 câu do quá CPU.

## M5. Hiệu lực và quan hệ (spec GĐ4)
1. Regex R1–R5 lúc ingest; cạnh chưa chắc chỉ hiện dạng cảnh báo.
2. `as_of` gắn cờ hiệu lực.

**Kiểm:** precision cạnh `verified` ≥ 95% trên ≥ 50 cạnh (2 agent gán nhãn độc lập) trước khi hiện "hết hiệu lực".

**Kết quả (2026-12-04):** kho không có cạnh nào trỏ tới văn bản trong kho, làm phương án thu gọn (người dùng chọn). Precision 55/60, chưa đạt 95%: chỉ cảnh báo, không ghi "hết hiệu lực". Chưa làm: `as_of`, ngày hiệu lực, LLM xác nhận.

## M6. Giao diện (spec GĐ6)
1. Trang hỏi đáp: stream, thẻ trích dẫn, căn cứ phụ, cảnh báo, từ chối kèm văn bản gần nhất.
2. Trang văn bản: mục lục, nguyên văn, tô đoạn quote.
3. Turnstile, rate-limit theo IP, giới hạn độ dài câu hỏi.

**Kiểm:** bấm trích dẫn ra đúng đoạn; vượt rate-limit trả 429; chạm trần chi tiêu thì không gọi LLM.

**Ghi chú 2026-12-04:** người dùng đổi thứ tự, làm M6 trước M5. Giao diện HTML/JS thuần trong `worker/public`. Chưa có: chọn ngày `as_of`, cảnh báo hiệu lực, quan hệ văn bản (chờ M5), URL Công báo, trang "Văn bản mới".

## M7. Đánh giá và chốt demo
1. Chạy bộ dev trên bản deploy, so với S-J60 Python.
2. holdout8 (≥ 150 câu) và mốc RAG thường theo spec GĐ7. **Đề xuất của tôi:** làm sau khi demo chạy; chưa chạy thì không công bố số chất lượng của bản deploy.
3. README: cách deploy, số đo thật, giới hạn.

## Hoãn
Container, R2, Queues, Cron, RSS và trang "Văn bản mới" (spec GĐ5); cache câu trả lời; trang admin.

## Rủi ro chính
| Rủi ro | Xử lý |
|---|---|
| CPU vượt 10 ms khi port đủ | Đo ở M3 và M4; chuyển việc sang ingest; cuối cùng trả 5 USD/tháng |
| FTS5 làm giảm độ đủ ngữ cảnh | M2 đo trước khi port |
| Verify theo node tốn CPU với văn bản dài | Tính sẵn bản flat; chỉ đọc node có thể chứa quote |
| Tiêu tiền ngoài ý muốn | Trần ngày và giới hạn tín dụng từ M4 |
