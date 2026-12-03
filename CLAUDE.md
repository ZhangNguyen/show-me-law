# LegalRAG

App hỏi đáp văn bản pháp luật Việt Nam, làm lại từ đầu.

## Luật cứng
1. **TUYỆT ĐỐI không đọc, grep, liệt kê hay tham chiếu `C:\AI\RAG`** (dự án cũ đã bỏ). Áp dụng cho mọi agent/subagent.
2. Mọi subagent làm việc trong `C:\AI\LegalRAG`, dùng đường dẫn tuyệt đối.
3. `docs/research/04_method_debate.md` bị nhiễm context dự án cũ: không đọc cho tới khi debate mới (05) kết thúc; sau đó chỉ dùng làm baseline so sánh.
4. Báo cáo research ghi vào `docs/research/`, có nguồn (URL/arXiv), ghi rõ cái gì đo thật / cái gì ước tính.
5. Chưa viết code app khi người dùng chưa duyệt spec + plan.

## Ràng buộc sản phẩm
- Deploy Cloudflare (Containers CPU 1–4 GiB, Workers, R2, D1, Cron, Queues). Không dùng Hugging Face.
- LLM/embedding qua OpenRouter (`OPENROUTER_API_KEY` có trong env).
- Ưu tiên: trích đúng văn bản/Điều/Khoản, đúng bản còn hiệu lực; phản hồi nhanh; cập nhật tăng dần.

## Dữ liệu
- `data/raw/`: 108 file .docx (2026).
- `data/eval/legal_benchmark_25.jsonl`: bộ eval gốc. `rag_outputs_*`, `ragas_results_*`: kết quả hệ thống cũ, chỉ tham khảo.
