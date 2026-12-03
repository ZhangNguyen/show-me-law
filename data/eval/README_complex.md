# legal_benchmark_complex

File: `legal_benchmark_complex.jsonl` (31 câu khó). Trường như v2 (`id, category, question, ground_truth, reference, expected_context_refs, source_excerpt, source_file, note`); câu không trả lời được có thêm `unanswerable: true` và `verify_keywords {absent, near}`. Nguồn: `scripts/eval/items_complex.py` -> `python scripts/eval/verify_complex.py --build`.

| category | số câu | ý nghĩa |
|---|---|---|
| multi_doc | 6 | phải gộp >=2 văn bản (Bộ + tỉnh, 2 QĐ cùng tỉnh, KH TP.HCM vs QĐ Vĩnh Long, chiến lược + NQ, TT sửa đổi + QĐ công bố TTHC) |
| multi_hop | 6 | Điều trả lời dẫn chiếu Điều/Khoản khác; gold gồm cả Điều được dẫn chiếu |
| table_appendix | 5 | đáp án nằm trong bảng/phụ lục (giá dịch vụ, danh mục TTHC, chế độ báo cáo, biểu thuế) |
| paraphrase | 5 | diễn đạt đời thường, ít trùng từ khóa (vd "nước giếng", "đất Cảng") |
| validity_reasoning | 5 | A sửa/bãi bỏ (một phần) B không có trong kho, chuyển tiếp giữ mẫu cũ, chú thích VBHN thay cụm từ, hiệu lực khác ngày ký |
| unanswerable | 4 | câu hợp lý, kho có nội dung gần giống nhưng khác đối tượng/địa phương; `expected_context_refs = []` |

Phủ 30 văn bản, 24 trong đó chưa dùng trong v2. Không nêu số hiệu văn bản trong câu hỏi, trừ 2 câu validity_reasoning nêu văn bản bị sửa đổi (không có trong kho).

## Kiểm chứng (`scripts/eval/verify_complex.py` -> `verify_report_complex.txt`)
- Excerpt: mỗi đoạn (ngăn bằng ` | `) phải có trong text của đúng file nguồn (NFC, NBSP -> space, gộp khoảng trắng; text lấy bằng `extract.py`); mỗi file trong `source_file` góp >= 1 đoạn: **91/91 đoạn, 27/27 câu đạt**.
- Điều: Điều đứng trước đoạn trích (dòng `Điều N.` gần nhất) phải là Điều của một ref gold cùng văn bản: 70/91 đoạn khớp tự động; 21 đoạn nằm trong phụ lục/bảng/chú thích VBHN nên bỏ qua (ref gán Điều ban hành phụ lục, thường Điều 1; ghi trong `note`).
- Unanswerable: 4/4 câu, mọi từ khóa `absent` xuất hiện ở 0/108 file; từ khóa `near` liệt kê file có nội dung gần giống (vd "Quân y 110" chỉ ở 563_QD-BYT; "tạm cư" chỉ ở 11_2026_QD-UBND của TP.HCM).
- Tổng: **31/31 câu PASS**.

## Chấm điểm
`python scripts/eval/score.py --gold data/eval/legal_benchmark_complex.jsonl --pred <out.jsonl>`. score.py đã bổ sung: câu có gold rỗng (unanswerable) chỉ chấm `abstain_no_cite` (1 nếu có output và không trích dẫn ref nào), tách riêng và không tính vào ALL. Self-check: `python scripts/eval/test_score.py`.

## Hạn chế
- Một người viết, chưa có người thứ hai rà; script chỉ chứng minh excerpt có thật và nằm đúng Điều, không chứng minh `ground_truth` đúng/đủ.
- Bỏ qua kiểm Điều cho đoạn trong phụ lục; Khoản/Điểm không được kiểm tự động.
- Unanswerable chỉ chứng minh bằng grep vài từ khóa; không loại trừ hết cách diễn đạt khác trong 108 file.
- Ô bảng chỉ chứa số (vd thuế suất "0") không đưa vào excerpt vì quá ngắn để kiểm; ground_truth vẫn nêu.
- Ngày "hiện hành" dựa trên ngày trong văn bản (tháng 3/2026); không xét văn bản ban hành sau ngoài kho.
- Một số câu dùng chung văn bản (11_2026_QD-UBND x2, 19_2026_QD-UBND x2, 48_VBHN x2, 1314 x1...); 31 câu là cỡ mẫu nhỏ.
