# legal_benchmark_v2

File: `legal_benchmark_v2.jsonl` (68 câu). Trường như bản 25 (id, question, ground_truth, reference, expected_context_refs, source_excerpt) + `category`, `source_file` (doc_number -> tên .docx trong data/raw), `note` (tuỳ chọn).

| category | số câu | ý nghĩa |
|---|---|---|
| no_doc_number | 41 | câu hỏi tự nhiên, không nêu số hiệu; 10 câu cần tổng hợp >=2 Điều/Khoản (trong đó 1 câu liên 2 văn bản) |
| validity | 27 | hiệu lực, thay thế/bãi bỏ, VBHN hợp nhất những VB nào, chuyển tiếp |

Loại văn bản (theo ref đầu tiên của câu): VBHN 28 câu (Luật hợp nhất + VBHN-BXD/BYT), QĐ 18, TT 10, NĐ 9, NQ-CP 2, Công điện 1; tổng 33 file trong 108.

## Quy ước
- `source_excerpt`: nhiều đoạn ngăn bằng ` | ` (mỗi đoạn là nguyên văn một chỗ trong file; câu nhiều khoản/văn bản thì có nhiều đoạn).
- `doc_number` viết dạng chuẩn có dấu (`437/QĐ-TTg`); bản 25 dùng `437/QD-TTG` -> scorer chuẩn hoá nên không ảnh hưởng.
- QĐ ban hành kèm Quy chế/Quy định có số Điều trùng (Điều 1 của QĐ vs Điều 1 của Quy chế): `article` là Điều của văn bản kèm theo, ghi trong `note`.
- Công điện / VBHN-header không có Điều: `article` rỗng (scorer chỉ so các trường gold có điền).
- `law_type` thêm "Văn Bản Hợp Nhất", "Công Điện".

## Kiểm chứng (scripts/eval/build_v2.py -> verify_report_v2.txt)
Mỗi đoạn excerpt phải xuất hiện (NFC, NBSP/khoảng trắng gộp) trong text của đúng file nguồn: **105/105 đoạn, 68/68 câu đạt**. Kiểm thêm tự động: số Điều của ref khớp Điều chứa excerpt (66/68 tự khớp; 2 còn lại là excerpt nhiều dòng và chú thích cuối VBHN, đã soát tay).
Chỉ chứng minh excerpt có trong file; việc `ground_truth` tóm đúng excerpt và Điều/Khoản gán đúng là do người viết đọc, chưa có người thứ hai rà.

## Chấm điểm
`python scripts/eval/score.py --gold data/eval/legal_benchmark_v2.jsonl --pred <out.jsonl>` (format output: docstring đầu score.py; mẫu: `sample_system_output_v2.jsonl`; self-check: `python scripts/eval/test_score.py`).
- Citation exact-match: doc / doc+Điều / doc+Điều+Khoản, dạng `_any` (>=1 ref gold khớp) và `_cov` (tỉ lệ ref gold khớp).
- recall@{1,3,5,10} trên `retrieved_refs` có thứ tự, mức doc và doc+Điều. Tách theo category + ALL. Câu thiếu trong output tính 0.
- Chuẩn hoá doc_number: bỏ dấu, Đ->D, Cyrillic->Latin, upper, bỏ khoảng trắng, bỏ đoạn năm `/YYYY`.
- Không chấm chất lượng câu trả lời (answer) — dùng judge/RAGAS hiện có.

## Hạn chế
- 68 câu, mỗi câu 1-4 ref; chỉ phủ 33/108 file; thiên về văn bản chứa quy định cụ thể (ít TB-VPCP, KH, CĐ, danh mục TTHC, bảng biểu/phụ lục).
- Câu `validity` chỉ hỏi điều kiểm chứng trực tiếp trong văn bản (hiệu lực/thay thế/bãi bỏ ghi trong chính file); không đánh giá hiệu lực "hiện hành" theo thời gian hay quan hệ ngầm giữa các văn bản.
- Một số VBHN/Điều trích dẫn có số chú thích `[n]` trong nguồn; câu hỏi tránh các dòng đó nên excerpt không chứa `[n]`.
- Một số câu "no_doc_number" vẫn có thể có đáp án trùng ở văn bản khác (ví dụ quy định 12 tháng/20 triệu) — đã chọn câu có từ khoá đặc thù nhưng chưa kiểm tra mơ hồ trên toàn 108 file.
- Trích văn bản bằng zipfile + regex (không python-docx, không tạo `.venv_b`); bảng (w:tbl) được lấy theo từng đoạn, không dựng cấu trúc ô.
