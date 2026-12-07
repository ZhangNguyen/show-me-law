# LegalRAG

Hỏi đáp văn bản pháp luật Việt Nam bằng tiếng Việt. Câu trả lời kèm đoạn trích nguyên văn tới từng Điều, Khoản; bấm vào đoạn trích sẽ mở văn bản gốc và tô đúng chỗ. Không tìm được căn cứ thì từ chối.

Demo: https://show-me-law.khang-nguyenminh2k4.workers.dev

> Bản thử nghiệm trên 108 văn bản năm 2026. Không phải tư vấn pháp lý. **Chưa kiểm tra đầy đủ hiệu lực văn bản.**

## Luồng một câu hỏi

1. Embed câu hỏi (bge-m3, Workers AI). Câu hỏi có số hiệu thì tìm thẳng văn bản đó.
2. Tìm lai: vector (Vectorize) và từ khoá (FTS5 trên D1, âm tiết và cặp âm tiết), gộp hạng bằng RRF.
3. Chọn văn bản, ghép ngữ cảnh theo cấu trúc Điều/Khoản.
4. Cổng từ chối bằng luật cố định, không gọi LLM.
5. `openai/gpt-6-luna` qua OpenRouter trả JSON gồm câu trả lời và các đoạn trích.
6. Code kiểm từng đoạn trích có nguyên văn trong ngữ cảnh; nhãn Điều/Khoản lấy từ cây văn bản, không lấy từ model.
7. Thiếu căn cứ thì chạy lượt 2 với phạm vi tìm rộng hơn. Jev chạy song song để khởi động lượt 2 sớm.

Chi phí LLM có trần theo ngày, mỗi IP tối đa 30 câu mỗi ngày, Turnstile bật khi đặt khoá.

## Công nghệ

| Phần | Dùng |
|---|---|
| Backend | Cloudflare Workers, TypeScript |
| Dữ liệu | D1 (SQLite, FTS5), Vectorize |
| Model | bge-m3 (Workers AI); GPT-6 Luna và Jev (OpenRouter) |
| Giao diện | HTML, CSS, JavaScript thuần (static assets), câu trả lời stream qua SSE |
| Nạp dữ liệu | Python, chạy trên máy cá nhân |

## Số đo

**Bản đã deploy**, gói Workers Free, 40 câu thuộc bộ dev, đo ngày 2026-12-04:

| Chỉ số | Kết quả |
|---|---|
| Trả lời xong | 37/40 (3 câu bị cắt do vượt CPU) |
| Thời gian xong, p50 / p95 | 3,3 s / 5,1 s |
| Chữ đầu tiên, p50 / p95 | 2,0 s / 3,7 s |
| Chi phí LLM mỗi câu | khoảng 0,0015 USD |
| CPU mỗi request, p50 / p95 | 112 ms / 356 ms (hạn gói Free: 10 ms) |

Giới hạn khi đọc số này: bộ dev đã được dùng để chỉnh hệ thống, mẫu nhỏ, và **nội dung câu trả lời chưa được chấm độc lập**. Chưa có số đo chất lượng của bản deploy trên bộ câu hỏi mới.

**Đo lại sau khi thêm cảnh báo hiệu lực** (2026-12-05, 10 câu lấy từ 40 câu trên, mẫu rất nhỏ):

| Chỉ số | Kết quả |
|---|---|
| Trả lời xong | 10/10 |
| Thời gian có kết quả, p50 / chậm nhất | 2,6 s / 7,3 s |
| Câu trả lời bắt đầu hiện (9 câu trả lời được), p50 / chậm nhất | 2,3 s / 6,7 s |
| Trích đúng văn bản | 9/9 câu có đáp án |
| Độ phủ đúng Điều (trung bình 9 câu) | 0,91 |
| Chi phí LLM mỗi câu | khoảng 0,0013 USD |

**Các phép kiểm khác** (chạy trên máy):

- Tìm từ khoá: đủ ngữ cảnh 482/553 câu khi thêm cặp âm tiết, 472 khi chỉ dùng âm tiết, mốc BM25 bằng Python là 485.
- Tô đoạn trích trên văn bản: 216/216 đoạn trích thật.
- Chữ trên trang văn bản khớp file Word từng ký tự (bỏ khoảng trắng): 106/108 văn bản.

Nhật ký thí nghiệm đầy đủ: [`docs/research/RESULTS_LOG.md`](docs/research/RESULTS_LOG.md).

## Giới hạn đã biết

- Hiệu lực chưa xử lý đầy đủ. Cảnh báo chỉ dựa trên điều 108 văn bản trong kho viết ra: dòng nhắc bãi bỏ, thay thế văn bản khác và chú thích sửa đổi trong văn bản hợp nhất. Không văn bản nào trong kho bị văn bản khác trong kho bãi bỏ, nên hệ thống không nói được chúng còn hiệu lực hay không.
- Luật trích dòng bãi bỏ, thay thế đúng 55/60 trên mẫu do hai agent gán nhãn (chưa có người rà), nên giao diện chỉ ghi "có dòng nhắc" kèm nguyên văn.
- Đoạn trích đúng nguyên văn chưa bảo đảm suy luận đúng.
- CPU vượt xa hạn gói Free; cần Workers Paid để chạy ổn định.
- 75/2026/NĐ-CP thiếu chữ ở một ô bảng trên trang đọc; 13/VBHN-BXD hiện thêm chú thích cuối trang.
- Chưa xử lý việc xoá văn bản. Chưa thử ở quy mô lớn hơn 108 văn bản.

## Thư mục

| Thư mục | Nội dung |
|---|---|
| `ingest/` | `.docx` thành SQL cho D1, vector cho Vectorize, HTML cho trang đọc |
| `worker/src/` | luồng hỏi đáp |
| `worker/public/` | giao diện |
| `worker/test/` | so bản TypeScript với bản Python |
| `data/` | 108 văn bản gốc, vector, bộ câu hỏi đánh giá |
| `experiments/`, `scripts/` | mã thí nghiệm giai đoạn nghiên cứu |
| `docs/` | spec, plan, báo cáo nghiên cứu |

## Dựng lại

Cần Python 3 (`numpy`), Node 22, tài khoản Cloudflare và khoá OpenRouter. Riêng việc tạo lại trang đọc cần thêm LibreOffice và `lxml`.

```bash
python ingest/build.py          # sinh ingest/out/ (dùng lại vector trong data/index/)
python ingest/relations.py      # bảng quan hệ cho cảnh báo hiệu lực

cd worker
npx wrangler d1 create legalrag # chép database_id vào wrangler.jsonc
npx wrangler vectorize create legalrag --dimensions=1024 --metric=cosine
npx wrangler vectorize create-metadata-index legalrag --property-name=doc --type=string
# đợi metadata index xuất hiện rồi mới chèn vector
npx wrangler d1 execute legalrag --remote --file=../ingest/out/batch-0001.sql
npx wrangler vectorize insert legalrag --file=../ingest/out/batch-0001.vectors.ndjson
npx wrangler secret put OPENROUTER_API_KEY
node release.mjs
```

Các bài test trong `worker/test/` cần dữ liệu chuẩn sinh từ bản Python (`experiments/*/out/`). Dữ liệu này không nằm trong repo, nên test chưa chạy được ngay sau khi clone.

## CI/CD

`.github/workflows/ci.yml`:
- **CI** (mỗi push và pull request): kiểm tra kiểu TypeScript của `worker/src` và biên dịch thử mã Python. Chưa chạy test tích hợp (`worker/test/*.ts`) vì chúng cần cơ sở dữ liệu `ingest/out/legalrag.sqlite`, file này không nằm trong git.
- **CD** (push lên `main`, sau khi CI đạt): `wrangler deploy` chỉ đưa **mã** Worker lên Cloudflare. Dữ liệu D1/Vectorize vẫn nạp tay bằng `node worker/release.mjs`.
- Cần hai secret trong GitHub (Settings, Secrets and variables, Actions): `CLOUDFLARE_API_TOKEN` (token tạo từ mẫu "Edit Cloudflare Workers") và `CLOUDFLARE_ACCOUNT_ID`. Khóa OpenRouter vẫn đặt trong Cloudflare bằng `wrangler secret put`, không đặt trên GitHub.
