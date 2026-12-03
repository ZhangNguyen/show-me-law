# holdout_blind (bộ holdout mù)

File: `holdout_blind.jsonl` (34 câu). Dùng để kiểm hệ thống **sau khi** thiết kế xong; không dùng để tinh chỉnh. Cùng format với `legal_benchmark_complex.jsonl` (`id, category, question, ground_truth, reference, expected_context_refs, source_excerpt, source_file, note`; unanswerable có `unanswerable: true` + `verify_keywords {absent, near}`). Nguồn: `scripts/eval/items_holdout.py` -> `python scripts/eval/verify_holdout.py --build`.

| category | số câu | ghi chú |
|---|---|---|
| multi_doc | 6 | NQ Chính phủ + Chỉ thị tỉnh (xăng dầu), NĐ mới + NQ tiếp tục áp dụng văn bản, 2 công điện, 2 kế hoạch CĐS của Bộ, TTHC nội bộ + NQ tiếp tục áp dụng, 2 tỉnh bãi bỏ QĐ |
| multi_hop | 5 | Điều dẫn chiếu Điều khác (NĐ ngân sách x3, VBHN hàng không x2) |
| table_appendix | 5 | hàng trong phụ lục/danh mục/danh sách |
| paraphrase | 5 | diễn đạt đời thường ("bệnh án giấy", "tôm chết", "sư phạm"...) |
| validity_reasoning | 5 | chuyển tiếp áp dụng văn bản đã hết hiệu lực, hiệu lực trước/sau ngày ký, văn bản B không có trong kho, ngày ký lệch năm |
| unanswerable | 4 | kho có nội dung gần giống (Mix50 vs Mix25, đại học vs thạc sĩ, thuốc lá điếu vs thuốc lá điện tử, Cửa Hội vs Cửa Lò) |
| single | 4 | câu dễ, một văn bản, không nêu số hiệu |

23 văn bản, 22 chưa dùng trong v2/complex (`10/VBHN-BXD` có trong v2 nhưng chỉ Điều 1). Không câu nào nêu số hiệu văn bản trong kho.

## Quy ước nhãn
- VBHN: trích chính VBHN (số hiệu VBHN + Điều/Khoản theo VBHN).
- Phụ lục/bảng: `article` = Điều ban hành phụ lục (thường Điều 1), thêm `appendix` và `row` vào ref.
- Văn bản không có Điều (Kế hoạch kèm theo QĐ, Công điện, Chỉ thị, Thông báo, NQ phiên họp): `article` = "", thêm `section` (Mục) và ghi trong `note`. score.py coi ref này là đích cấp văn bản.
- `year` lấy từ dòng ngày; riêng `789/QĐ-UBND` ghi đè 2026 (header ghi 2025, lỗi đánh máy; xem ho_vr_04).

## Kiểm chứng (`verify_report_holdout.txt`)
- Excerpt nguyên văn: **97/97 đoạn có trong đúng file nguồn**, mọi file nguồn góp >= 1 đoạn.
- Điều: 57 đoạn khớp Điều gold tự động; 40 đoạn nằm trong phụ lục/danh mục/văn bản kèm theo nên bỏ qua (verify_holdout coi dòng chứa "(Kèm theo"/"(Ban hành kèm theo" là mở vùng kèm theo).
- Unanswerable: 4/4, mọi từ khóa `absent` có ở 0/108 file.
- Không trùng: 0 đoạn excerpt và 0 câu hỏi trùng (hoặc chứa nhau, với đoạn >= 25 ký tự) với complex/v2.
- Tổng: **34/34 PASS**. Kiểm thêm: chấm điểm oracle (cited = gold) bằng score.py cho 1.0 ở mọi category.

## Hạn chế
- Một người viết, chưa có người thứ hai rà; script chỉ chứng minh excerpt có thật và nằm đúng Điều, không chứng minh `ground_truth` đúng/đủ.
- `73/2026/NĐ-CP` chiếm 6/34 câu, `10/2026/NQ-CP` 3 câu, `10/VBHN-BXD` 3 câu.
- 40/97 đoạn không được kiểm Điều (nằm trong phụ lục/kế hoạch kèm theo); Khoản/Điểm không được kiểm tự động.
- Unanswerable chỉ chứng minh bằng grep từ khóa.
- ho_vr_05: ngày hiệu lực của Thông tư 07/2026/TT-BCT không có trong kho; đáp án chỉ xét hiệu lực của quyết định công bố TTHC.
