# Brief: debate 2, thiết kế pipeline đầy đủ

## Đầu vào bắt buộc đọc
- `C:\AI\LegalRAG\docs\research\05_method_debate_clean.md`: kiến trúc đã hội tụ ở debate 1, số đo, kết quả sơ bộ trên bộ câu khó (mục 6b), so sánh với baseline 04 (mục 7).
- `C:\AI\LegalRAG\docs\research\01_document_structure.md`, `02_ocr_evaluation.md`, `03_source_tracking.md`.
- Eval:
  - `C:\AI\LegalRAG\data\eval\legal_benchmark_v2.jsonl` (68 câu)
  - `C:\AI\LegalRAG\data\eval\legal_benchmark_complex.jsonl` (31 câu khó, xem `README_complex.md`)
  - `C:\AI\LegalRAG\data\eval\legal_benchmark_25.jsonl`
  - Chấm điểm: `C:\AI\LegalRAG\scripts\eval\score.py`
- Code thí nghiệm debate 1 có thể đọc và tái sử dụng bằng cách copy sang thư mục của mình, không sửa tại chỗ:
  - `C:\AI\LegalRAG\experiments\C\` (dense cấp Điều, có cache embedding `emb_qwen3_8b.npy`; context sufficiency trong `exp9_context.py`; relations regex trong `exp7_relations.py`; bộ câu khó trong `exp11_complex.py`)
  - `C:\AI\LegalRAG\experiments\D\` (router danh mục, đọc nguyên văn bản: `nav2.py`, `complex.py`)

## Nhược điểm đã biết cần khắc phục (từ bộ câu khó)
1. **Câu nhiều văn bản:** top-5 Điều chia cho 2–3 văn bản thì không đủ; văn bản sửa đổi không được kéo vào (cx_md_05); mục nằm sâu trong Chiến lược/Đề án kèm QĐ bị lọt (cx_md_04).
   - Ý tưởng sửa: tách câu hỏi con; chia chỗ theo văn bản; tự kéo đoạn sửa đổi theo bảng relations; cắt văn bản kèm theo theo Mục/Phần; đọc nguyên văn bản khi độ tin cậy thấp.
2. **Thiếu trích dẫn phụ** (Điều hiệu lực, Điều được dẫn chiếu).
   - Ý tưởng sửa: luôn kèm header và Điều hiệu lực; bổ sung citation bằng quy tắc cố định; prompt yêu cầu trích mọi Điều đã dùng.
3. **Bảng/phụ lục bị 0 điểm** do quy ước nhãn.
   - Ý tưởng sửa: node Phụ lục/Mục/STT, chunk theo dòng bảng có kèm dòng tiêu đề; citation dạng `số hiệu › Phụ lục I › STT 4`; sửa gold + score.py.
4. **Câu kho không có đáp án:** nhánh retrieval chưa được thử.
   - Ý tưởng sửa: ngưỡng điểm + quote phải khớp nguyên văn, nếu không thì từ chối; đo cả từ chối đúng và từ chối nhầm.
5. **Hiệu lực:** relations regex precision chỉ khoảng 55%.
   - Ý tưởng sửa: regex tìm ứng viên, LLM xác nhận một lần lúc ingest, hàng chờ người duyệt; mô hình phiên bản `valid_from/valid_to` + as_of; VBHN chỉ để hiển thị, trích dẫn trỏ văn bản gốc (lấy từ 04).
6. **Đo lường:** chưa chấm nội dung câu trả lời; latency chưa hợp lệ (gộp câu, model free); mẫu nhỏ; chưa có tập holdout.

Đây là các ý tưởng ban đầu, không bắt buộc. Được bác bỏ hoặc thay thế nếu có số đo.

## 8 thành phần pipeline cần thiết kế đầy đủ
1. Phát hiện văn bản mới (Công báo RSS…) và thông báo người dùng.
2. Tải về + parse (docx/HTML/PDF) thành cây có văn bản con, phụ lục, bảng, chú thích VBHN.
3. Hiệu lực và quan hệ (sửa đổi/thay thế/bãi bỏ/hợp nhất, phiên bản, as_of).
4. Index và lưu trữ (D1, FTS5, Vectorize, R2; embedding ở đâu); cập nhật tăng dần.
5. Định tuyến câu hỏi và tìm kiếm (có số hiệu / không / nhiều văn bản / mơ hồ).
6. Ghép ngữ cảnh (top-k, dẫn chiếu, sửa đổi, phụ lục, đọc nguyên văn bản, ngưỡng).
7. Sinh câu trả lời + kiểm chứng (citation, quote, hiệu lực, từ chối) + streaming.
8. Cache, quan sát/log, đánh giá liên tục (eval, holdout, judge) và vận hành (chi phí, giới hạn Cloudflare).

## Ràng buộc
- **Hạ tầng:** Cloudflare (Containers CPU 1–4 GiB, Workers, R2, D1, Cron, Queues, Vectorize). LLM/embedding qua OpenRouter. Model nhỏ self-host chỉ khi chứng minh đáng.
- **Ưu tiên:** trích đúng văn bản/Điều/Khoản, đúng bản còn hiệu lực; phản hồi nhanh; cập nhật tăng dần nhanh.
- **Ngân sách thí nghiệm:**
  - Credit trả phí còn khoảng 0,07 USD; mỗi agent tối đa 0,02 USD, chỉ dùng cho query embedding.
  - Quota model free (khoảng 50 request/ngày toàn tài khoản) hôm nay ĐÃ HẾT, reset 00:00 UTC.
  - Thí nghiệm ưu tiên loại KHÔNG gọi LLM: context sufficiency (ngữ cảnh có chứa đoạn gold không), recall@k, độ chính xác parser/relations, số token, latency của phần tất định.
  - Nếu dùng LLM: model free, tối đa 3 request/agent/vòng, xử lý 429.
- **Holdout:** không chỉnh tham số trên toàn bộ bộ câu khó rồi báo điểm trên chính nó. Chia dev/holdout và ghi rõ.
