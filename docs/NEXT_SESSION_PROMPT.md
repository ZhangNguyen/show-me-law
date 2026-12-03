Bối cảnh: Đây là dự án LegalRAG làm lại từ đầu tại C:\AI\LegalRAG — app hỏi đáp văn bản pháp luật Việt Nam. Repo hiện chỉ có:
- data/raw/: 108 file .docx (QĐ, NĐ, TT, NQ, VBHN, TB, CĐ, KH... năm 2026)
- data/eval/: bộ câu hỏi legal_benchmark_*.jsonl (25 câu) + kết quả của hệ thống cũ (rag_outputs_*, ragas_results_* — chỉ để tham khảo)
- docs/research/01_document_structure.md, 02_ocr_evaluation.md, 03_source_tracking.md: dùng được.
- docs/research/04_method_debate.md: BỊ NHIỄM context dự án cũ — KHÔNG đọc và KHÔNG đưa cho agent nào cho tới khi debate mới kết thúc; sau đó chỉ dùng làm "baseline để so sánh".

Luật cứng:
1. TUYỆT ĐỐI không đọc, grep, hay tham chiếu C:\AI\RAG (dự án cũ đã bỏ). Ghi luật này vào CLAUDE.md của repo trước tiên, và nhắc lại trong prompt của MỌI subagent.
2. Mọi subagent làm việc trong C:\AI\LegalRAG, dùng đường dẫn tuyệt đối.
3. Không gợi ý sẵn phương pháp cụ thể (hybrid, BM25, rerank, Qdrant, GraphRAG...) trong prompt cho agent debate — chỉ đưa yêu cầu + dữ liệu + 3 báo cáo 01–03. Để agent tự tìm.
4. Mỗi báo cáo ghi vào docs/research/, có nguồn (URL/arXiv), ghi rõ cái gì đo thật / cái gì ước tính.

Ràng buộc sản phẩm:
- Deploy trên Cloudflare (Containers CPU 1–4 GiB, Workers, R2, D1, Cron, Queues). Không deploy Hugging Face nữa.
- LLM/embedding qua API (OpenRouter); có thể có model nhỏ self-host nơi khác nếu chứng minh đáng.
- Cần: độ chính xác cao (trích đúng văn bản/Điều/Khoản, đúng bản còn hiệu lực), phản hồi nhanh, mở rộng và build lại nhanh khi có văn bản mới (cập nhật tăng dần).
- Tính năng: tự phát hiện văn bản mới (Công báo RSS là nguồn chính theo báo cáo 03) và thông báo người dùng.

Việc cần làm — spawn song song:
A. (Sonnet, effort low) Hoàn thiện báo cáo 01: báo cáo cũ chỉ đọc tay 12/108 file. Đọc thêm tới ~54 file (rải đều các loại), cập nhật 01_document_structure.md, ghi rõ phần bổ sung.
B. (Sonnet, effort medium) Mở rộng bộ eval: viết ~40 câu KHÔNG nêu số hiệu văn bản + ~20 câu về hiệu lực/sửa đổi/thay thế, mỗi câu có đáp án và trích dẫn chuẩn (số hiệu + Điều + Khoản) lấy từ data/raw. Lưu data/eval/legal_benchmark_v2.jsonl cùng format bộ cũ. Kèm script chấm điểm đơn giản (citation exact-match, recall@k).
C+D. (2 agent Opus, effort high) Debate phương pháp trả lời, tối đa 5 vòng, tôi (orchestrator) chuyển lập luận qua lại:
   - Agent C bảo vệ hướng "retrieval truyền thống tối ưu nhất có thể".
   - Agent D bắt buộc bảo vệ hướng KHÔNG dựa vào chunk retrieval: ví dụ LLM agent tự duyệt mục lục/cấu trúc và đọc từng Điều, long-context/CAG theo từng văn bản, KV-cache cho model nhỏ, fine-tune/distill model nhỏ, hoặc hướng khác D tự tìm từ paper mới.
   - Cả hai: tự research paper (khuyến khích 2025–2026), đánh giá cả GraphRAG (người dùng nghi khó mở rộng) và JEPA (người dùng nhắc tới), phân tích độ trễ, chi phí, khả năng build lại tăng dần trên Cloudflare.
   - Từ vòng 2 trở đi, mỗi bên PHẢI làm một thí nghiệm nhỏ chạy thật trên data/raw + bộ eval (cũ và v2 nếu B xong) để chứng minh luận điểm — số đo thật thắng lập luận.
   - Dừng khi cả hai viết "CONVERGED" hoặc hết 5 vòng; nếu còn tranh chấp ở điểm kiểm chứng được, orchestrator tự kiểm chứng rồi chốt.
   - Orchestrator viết kết quả vào docs/research/05_method_debate_clean.md, sau đó mới so sánh với 04 (baseline) và nêu khác biệt.

Sau khi xong: tóm tắt cho tôi bằng tiếng Việt (ngắn gọn), nêu rõ agent nào không làm đủ việc được giao, rồi đề xuất bước tiếp theo (spec + plan triển khai). Chưa viết code app khi tôi chưa duyệt.
