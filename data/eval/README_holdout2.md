# holdout2_blind (bộ holdout mù thứ hai)

File: `holdout2_blind.jsonl` (40 câu). Chỉ dùng để kiểm hệ thống **sau khi** thiết kế xong, không dùng để tinh chỉnh.
Cùng format với `holdout_blind.jsonl`: `id, category, question, ground_truth, reference, expected_context_refs, source_excerpt, source_file, note`. Câu unanswerable có `expected_context_refs: []`, `unanswerable: true`, `verify_keywords {absent, near}`.

## Cách tạo
- Người viết chỉ đọc `data/raw/*.docx` (qua `scripts/eval/extract.py`), các README eval, các `.jsonl` benchmark (để học format và tránh trùng) và `scripts/eval/score.py`. **Không** đọc `experiments/`, `docs/research/`, nên câu hỏi không bị ảnh hưởng bởi pipeline.
- Nguồn: `scripts/eval/items_holdout2.py`. Build + kiểm: `python scripts/eval/verify_holdout2.py --build`, viết ra:
  - `holdout2_blind.jsonl`
  - `verify_report_holdout2.txt` (báo cáo kiểm từng câu)
  - `holdout2_evidence.jsonl` (mỗi dòng một đoạn trích nguyên văn: `id, doc_number, file, article_found, zone, segment`)
- `verify_holdout2.py` sao từ `verify_holdout.py`, có 3 thay đổi: đường dẫn tương đối theo repo; kiểm trùng thêm với `holdout_blind.jsonl` và `legal_benchmark_25.jsonl`, và chỉ tính trùng khi **cùng văn bản** (câu khuôn mẫu như "Quyết định này có hiệu lực thi hành kể từ ngày ký ban hành." lặp ở nhiều văn bản khác nhau); dòng "(Ban hành theo Quyết định ..." cũng được coi là mở vùng phụ lục.

## Phân bố
| category | số câu | ghi chú |
|---|---|---|
| paraphrase | 12 | không nêu số hiệu, diễn đạt đời thường ("mương, cống của xã", "máy bay nhỏ tự bay đi chơi", "chép dự phòng dữ liệu"...) |
| validity_reasoning | 8 | áp dụng NĐ cũ cho hành vi xảy ra trước ngày hiệu lực, luật cũ hết hiệu lực, QĐ thay thế/bãi bỏ QĐ trước, TTHC được sửa đổi |
| multi_doc | 6 | 2 TB kết luận, NQ phiên họp + NQ chương trình lập pháp, TB + HD kỳ họp HĐND, QĐ BYT + QĐ BHXH, 2 QĐ TTg, NQ (phụ lục) + TB |
| table_appendix | 5 | bảng tương quan mã số, TTHC trong phụ lục (2), chỉ tiêu trong phụ lục, bảng giá dịch vụ |
| multi_hop | 5 | nối Điều trong cùng văn bản (mức phạt + hệ số tổ chức, dẫn chiếu Điều 19, Điều 40 + 42, Điều 43 + 45, Điều 2 + 3) |
| unanswerable | 4 | kho có nội dung gần giống: BV Quân y 103 vs 110, Quỹ PCTT Đà Nẵng vs Hà Nội, người cao tuổi Quảng Ngãi vs Quảng Trị, TT dữ liệu Huế vs Cần Thơ |

Không câu nào nêu số hiệu của văn bản trong kho (kiểm bằng regex). Câu validity được nhắc tới văn bản cũ đã hết hiệu lực bằng mô tả hoặc năm, không dùng số hiệu.

## Văn bản dùng (33 file; 19 file chưa xuất hiện trong bộ eval nào trước đây)
Cột "cũ" là số câu trong 25/v2/complex/holdout có ref tới văn bản đó. Với văn bản đã dùng, holdout2 hỏi Điều/mục khác và không lặp đoạn trích.

| số hiệu | file | câu holdout2 | cũ |
|---|---|---|---|
| `108/TB-VPCP` | 108_TB-VPCP_696629.docx | 1 | 0 |
| `110/TB-VPCP` | 110_TB-VPCP_696889.docx | 1 | 0 |
| `1176/QĐ-BQP` | 1176_QD-BQP_697545.docx | 2 | 0 |
| `11/VBHN-BXD` | 11_VBHN-BXD_697808.docx | 1 | 3 |
| `124/TB-VPCP` | 124_TB-VPCP_697647.docx | 1 | 0 |
| `12/VBHN-BXD` | 12_VBHN-BXD_697641.docx | 1 | 2 |
| `13/VBHN-BXD` | 13_VBHN-BXD_697807.docx | 1 | 5 |
| `1563/HD-UBTVQH15` | 1563_HD-UBTVQH15_697507.docx | 1 | 1 |
| `1709/QĐ-BKHCN` | 1709_QD-BKHCN_697318.docx | 1 | 0 |
| `17/2026/TT-BQP` | 17_2026_TT-BQP_697147.docx | 1 | 3 |
| `207/QĐ-BHXH` | 207_QD-BHXH_697317.docx | 1 | 0 |
| `26/2026/QĐ-UBND` | 26_2026_QD-UBND_697648.docx | 2 | 1 |
| `33/NQ-CP` | 33_NQ-CP_696496.docx | 1 | 0 |
| `33/VBHN-VPQH` | 33_VBHN-VPQH_697701.docx | 3 | 2 |
| `382/QĐ-CHQ` | 382_QD-CHQ_697643.docx | 2 | 0 |
| `41/NQ-CP` | 41_NQ-CP_697462.docx | 1 | 0 |
| `422/QĐ-TTg` | 422_QD-TTg_697174.docx | 2 | 0 |
| `42/NQ-CP` | 42_NQ-CP_697326.docx | 1 | 0 |
| `437/QĐ-TTg` | 437_QD-TTg_697859.docx | 1 | 3 |
| `47/NQ-CP` | 47_NQ-CP_697719.docx | 1 | 1 |
| `48/VBHN-VPQH` | 48_VBHN-VPQH_697845.docx | 1 | 4 |
| `49/VBHN-VPQH` | 49_VBHN-VPQH_697844.docx | 1 | 6 |
| `501/QĐ-BGDĐT` | 501_QD-BGDDT_696937.docx | 1 | 0 |
| `563/QĐ-BYT` | 563_QD-BYT_696825.docx | 1 | 1 |
| `580/QĐ-BYT` | 580_QD-BYT_696826.docx | 1 | 0 |
| `582/QĐ-BYT` | 582_QD-BYT_696935.docx | 1 | 0 |
| `658/QĐ-BYT` | 658_QD-BYT_697809.docx | 1 | 0 |
| `71/2026/NĐ-CP` | 71_2026_ND-CP_697024.docx | 2 | 1 |
| `74/2026/NĐ-CP` | 74_2026_ND-CP_697543.docx | 2 | 2 |
| `795/QĐ-UBND` | 795_QD-UBND_697080.docx | 1 | 0 |
| `846/QĐ-BNNMT` | 846_QD-BNNMT_697671.docx | 2 | 0 |
| `97/TB-VPCP` | 97_TB-VPCP_696624.docx | 1 | 0 |
| `99/TB-VPCP` | 99_TB-VPCP_696626.docx | 1 | 0 |

File chứa nội dung "gần giống" cho câu unanswerable (không phải gold): 563_QD-BYT, 972_QD-UBND, 795_QD-UBND, 26_2026_QD-UBND.

## Quy ước nhãn (giống holdout)
- VBHN: trích chính VBHN (số hiệu VBHN + Điều/Khoản theo VBHN).
- Bảng/phụ lục: `article` = Điều ban hành phụ lục (thường Điều 1), thêm `appendix`/`row`. Văn bản không có Điều (NQ 41/NQ-CP): `article` = "".
- Văn bản không có Điều (Thông báo, NQ phiên họp, Hướng dẫn): `article` = "", thêm `section`; score.py coi là đích cấp văn bản.
- Kế hoạch/Đề án/Chương trình kèm theo QĐ: `article` = "Điều 1" + `section`. Quy chế kèm theo QĐ: `article` = Điều của Quy chế (vd. 26/2026/QĐ-UBND Điều 15); riêng h2_vr_08 là Điều 2 của QĐ ban hành (ghi trong `note`).

## Kiểm chứng (đã chạy thật)
- `verify_holdout2.py --build`: **40/40 PASS**; **85/85 đoạn trích có nguyên văn trong đúng file nguồn**, mọi file nguồn góp ≥ 1 đoạn; kiểm Điều 85/85 (62 khớp Điều gold tự động, 23 nằm trong phụ lục/kế hoạch kèm theo nên bỏ qua); 0 đoạn trùng (cùng văn bản) với 25/v2/complex/holdout; 0 câu hỏi trùng nguyên văn.
- Unanswerable 4/4: mọi từ khóa `absent` xuất hiện ở 0/108 file; từ khóa `near` có trong đúng file gần giống.
- Kiểm format bằng score.py với dự đoán = gold (cited_refs = retrieved_refs = expected_context_refs; unanswerable thì cited rỗng):
  ```
  python scripts/eval/score.py --gold data/eval/holdout2_blind.jsonl --pred <oracle.jsonl>
  ```
  Kết quả: mọi `cite_doc*_any/_cov` = 1.000 ở mọi category, `abstain_no_cite` = 1.000, `recall@10_doc` = `recall@10_doc_art` = 1.000, không thiếu id. `recall@1`/`recall@3` < 1 ở multi_doc/multi_hop/validity là do câu có nhiều đích (2–4 Điều hoặc văn bản) và các ref cùng Điều xếp liền nhau; không phải lỗi format.

## Hạn chế
- Một người viết, chưa có người thứ hai rà. Script chứng minh đoạn trích có thật và nằm đúng Điều, **không** chứng minh `ground_truth` đúng và đủ; Khoản/Điểm không được kiểm tự động.
- 23/85 đoạn nằm trong phụ lục/kế hoạch kèm theo nên không kiểm Điều.
- Câu unanswerable chỉ được chứng minh bằng grep từ khóa.
- h2_md_01 đến h2_md_03 nối các văn bản cùng thời điểm nhưng khác chủ đề; đây là câu hỏi ghép, không phải dẫn chiếu pháp lý giữa hai văn bản.
- Kiểm trùng với bộ cũ chỉ so đoạn trích cùng văn bản và câu hỏi trùng nguyên văn, không bắt được câu hỏi diễn đạt khác nhưng cùng ý.
