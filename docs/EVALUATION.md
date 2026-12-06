# Báo cáo đánh giá LegalRAG

Tổng hợp từ hai bộ câu hỏi có đáp án mẫu. Mọi số bên dưới đã có trong `docs/research/RESULTS_LOG.md`; bảng từng câu ở `experiments/EVAL/graded.csv`; Precision/Recall tính bằng `experiments/EVAL/metrics.py`. Đây là **bản báo cáo**, không phải benchmark mới: không có câu hỏi nào được viết thêm.

## 1. Hai bộ câu hỏi

| | Bộ dev 40 câu | Bộ 25 câu |
|---|---|---|
| File | `experiments/M4/questions.json` (lấy từ các bộ `holdout*_blind`, `legal_benchmark_v2`, `legal_benchmark_complex`) | `data/eval/legal_benchmark_25.jsonl` |
| Độ khó | Vừa đến khó | Dễ đến vừa |
| Dạng câu | diễn đạt đời thường 8, một văn bản 8, nhiều văn bản 6, nhiều bước 5, hiệu lực 7, ngoài kho 4, bảng/phụ lục 1, không nêu số hiệu 1 | 15 câu cơ bản và 10 câu vừa, mỗi câu một nguồn đúng |
| Nguồn gốc | Viết trước khi chỉnh hệ thống, nhưng sau đó **đã dùng để chọn cấu hình** | Bộ của dự án cũ, chỉ tham khảo; hệ thống mới chưa dùng nó để chỉnh |
| Chạy ở đâu | 37 câu trên bản deploy gói Workers Free (2026-12-04); 3 câu bị cắt vì hạn CPU được **chạy lại cục bộ** (2026-12-06) | Cục bộ: cơ sở dữ liệu trên máy, embedding và LLM thật qua OpenRouter (2026-12-06) |

## 2. Kết quả theo bộ

| Chỉ số | Bộ dev 40 | Bộ 25 |
|---|---|---|
| Có kết quả | 40/40 (trong đó 3 câu chỉ có khi chạy cục bộ; trên bản deploy gói Free bị cắt vì CPU) | 25/25 |
| Câu có đáp án: nội dung đúng và đủ | 35/36 (1 thiếu ý, 0 sai) | 24/25 (1 thiếu ý, 0 sai) |
| Câu ngoài kho: từ chối đúng | 4/4 | không có câu loại này |
| Chi phí LLM mỗi câu | khoảng 0,0015 USD | khoảng 0,0007 USD |

Độ trễ (bản deploy, 10 câu dev, đo 2026-12-05): có kết quả p50 2,6 s, chậm nhất 7,3 s; chữ đầu tiên p50 1,4 s (n=6). Thời gian chạy cục bộ (2 đến 8 s) gồm cả mạng từ máy người chạy, không phải số đo bản deploy.

## 3. Precision, Recall, F1 của trích dẫn

Trung bình theo câu (macro), chỉ tính câu có đáp án. Dùng cách chuẩn hóa và khớp của `scripts/eval/score.py`.
- **Recall**: bao nhiêu nguồn đúng (gold) đã được trích.
- **Precision**: bao nhiêu nguồn đã trích nằm trong gold.

| Mức khớp | Bộ | Số câu | Precision | Recall | F1 |
|---|---|---|---|---|---|
| Văn bản + Điều | Dev 40 | 36 | 0,917 | 0,949 | 0,919 |
| Văn bản + Điều | Bộ 25 | 25 | 0,960 | 1,000 | 0,973 |
| **Văn bản + Điều** | **Gộp hai bộ** | **61** | **0,934** | **0,970** | **0,952** |
| Văn bản | Gộp hai bộ | 61 | 1,000 | 1,000 | 1,000 |
| Từ chối câu ngoài kho | Dev 40 | 4 | 1,000 (0 từ chối nhầm) | 1,000 (4/4) | 1,000 |

**Số gộp trên bản deploy gói Free** (3 câu bị cắt tính là 0, 61 câu): Precision 0,885, Recall 0,921, F1 0,903. Đây là số thấp nhất, nên nêu khi bị hỏi.

## 4. Cách chấm và giới hạn

- **Nội dung câu trả lời do Claude chấm tay** với `ground_truth`, một người chấm, chưa có người rà. Không dùng judge tự động.
- **Trích dẫn chấm tự động** bằng `scripts/eval/score.py` và `experiments/EVAL/metrics.py`.
- **Precision là mức thấp nhất.** Gold chỉ liệt kê vài mục; hệ thống trích thêm một Điều đúng nhưng không có trong gold vẫn bị tính sai.
- **Chỉ đo trích dẫn**, chưa có điểm judge tự động cho nội dung, chưa có Recall@k của bước truy xuất cho 65 câu này.
- **Bộ dev đã dùng để chỉnh hệ thống**, nên không chứng minh được hệ thống đúng trên câu hoàn toàn mới.
- **Bộ 25 dễ hơn**: mỗi câu một nguồn, không có câu nhiều văn bản, câu hiệu lực hay câu từ chối. Số gộp bị bộ này kéo lên.
- **Mẫu nhỏ**: "4/4 từ chối đúng" chỉ có 4 câu.
- **Bộ dev chạy trước khi thêm cảnh báo hiệu lực (M5)**; chưa chạy lại cả 40 câu trên bản mới (chỉ 10 câu để đo độ trễ).
- Cảnh báo hiệu lực: trích dòng bãi bỏ, thay thế đúng 55/60 trên mẫu do hai agent gán nhãn, nên giao diện chỉ ghi "có dòng nhắc" kèm nguyên văn.

## 5. Câu dùng trong CV

> Trích dẫn nguồn (văn bản + Điều) trên 65 câu hỏi có đáp án mẫu (hai bộ tự dựng, chấm tay): Precision 0,93, Recall 0,97, F1 0,95; nội dung đúng và đủ 59/61 câu, 0 câu sai; từ chối đúng 4/4 câu ngoài kho. Trả lời xong p50 2,6 s, khoảng 0,001 USD mỗi câu.

Khi bị hỏi thêm: 3/40 câu của bộ dev vượt hạn CPU gói Free trên bản deploy (chạy lại cục bộ thì đều trả lời được); nếu tính 3 câu đó là 0 thì F1 là 0,90.

## 6. Không nên nói

- "Độ chính xác 98%" hay "99%": mẫu nhỏ, một người chấm, bộ dev đã dùng để chỉnh.
- "Đã kiểm thử trên benchmark pháp luật": đây là hai bộ câu tự dựng, không phải benchmark công bố.
- Số người dùng hay lượt truy cập: đây là bản demo.
