# holdout3_blind (bộ holdout mù thứ ba)

File: `holdout3_blind.jsonl` (48 câu). Chỉ dùng để kiểm hệ thống **sau khi** thiết kế xong, không dùng để tinh chỉnh.
Cùng format với `holdout2_blind.jsonl`: `id, category, question, ground_truth, reference, expected_context_refs, source_excerpt, source_file` (+ `note` nếu có). Câu unanswerable có `expected_context_refs: []`, `unanswerable: true`, `verify_keywords {absent, near}`.

## Cách tạo
- Người viết chỉ đọc `data/raw/*.docx` (qua `scripts/eval/extract.py`), các README eval, các `.jsonl` benchmark (để học format và tránh trùng) và `scripts/eval/score.py`. **Không** đọc `experiments/`, `docs/research/`.
- Nguồn: `scripts/eval/items_holdout3.py`. Build + kiểm: `python scripts/eval/verify_holdout3.py --build`, sinh ra:
  - `holdout3_blind.jsonl`
  - `verify_report_holdout3.txt` (báo cáo kiểm từng câu, từng đoạn trích, kèm Điều/Khoản/Điểm tìm thấy)
  - `holdout3_evidence.jsonl` (mỗi dòng một đoạn trích nguyên văn: `id, doc_number, file, article_found, clause_found, point_found, zone, segment`)
- `verify_holdout3.py` sao từ `verify_holdout2.py`, thêm:
  - Kiểm lần 2 Khoản/Điểm: với đoạn không nằm trong phụ lục, Khoản = dòng `N.` gần nhất và Điểm = dòng `x)` gần nhất sau tiêu đề Điều; Khoản tìm thấy phải là Khoản gold của Điều đó, Điểm phải khớp Điểm gold (nếu gold nêu Điểm); mỗi ref gold có Khoản phải có ít nhất một đoạn trích nằm đúng Khoản đó. Đã sửa lỗi bản sao cũ: `num()` làm mất điểm dạng chữ (a, b, đ) nên phép so Điểm trước đó không chạy.
  - Không ref gold nào (văn bản, Điều, Khoản) trùng ref của 25/v2/complex/holdout/holdout2; ref cấp Điều trùng bất kỳ ref cũ nào cùng Điều cũng bị loại (ref phụ lục/mục được miễn, trùng đoạn trích vẫn kiểm).
  - Kiểm trùng đoạn trích (cùng văn bản) và câu hỏi nguyên văn với cả 5 bộ cũ.

## Phân bố
| category | số câu | ghi chú |
|---|---|---|
| multi_hop | 12 | dẫn chiếu nội bộ trong cùng văn bản (12 văn bản khác nhau): Điều 27→26, 24→23, 25→24 (hàng không); 58→59 (nhà lưu trú công nhân); Quy chế dân chủ 14→11; Luật Khiếu nại 55→53; Luật Tố cáo 64→63; GDQP-AN 25→23; Luật Đường bộ 59→60; NĐ năng lượng nguyên tử 44→43; NĐ ngân sách 21→19; NĐ tài sản thủy lợi 16→21 |
| multi_doc | 10 | gồm 2 cặp sửa đổi/bãi bỏ + gốc: VBHN NĐ 92/2016 (bãi bỏ Điều 5–19) + VBHN NĐ 30/2013; TT 17/2026 (sửa TT 25/2018) + QĐ công bố TTHC theo TT đó. Còn lại: công điện trung ương + chỉ thị tỉnh (xăng dầu), quy trình Vĩnh Long + kế hoạch TP.HCM (ĐKKD), 2 công điện, 2 thông báo kết luận (sân bay), 2 VBHN hàng không, 2 QĐ TTg, 2 QĐ BCT, NĐ 75 + NĐ 73 |
| paraphrase | 8 | không nêu số hiệu, diễn đạt lại ("tàu siêu tốc dọc chiều dài đất nước", "công trình, khu đất bị đình trệ", "giấy phép hành nghề đông y"...) |
| table_appendix | 6 | danh mục nhiệm vụ (NQ CP), thuyết minh quyết toán, bảng xếp loại đường tỉnh, danh mục thuốc, danh mục bệnh thủy sản, danh mục báo cáo bị bãi bỏ |
| validity_reasoning | 6 | điều khoản chuyển tiếp (2), bãi bỏ một phần TT, QĐ thay thế quy chế cũ, QĐ bãi bỏ văn bản tỉnh cũ sau sáp nhập (2) |
| unanswerable | 6 | gần chủ đề, gold rỗng: ATGT trường học Hà Nội (kho có TP.HCM), xếp loại đường tỉnh Nghệ An (kho có Quảng Trị), hạn mức đất tôn giáo An Giang (kho có Đồng Tháp), kiểm tra ĐKKD Cà Mau (kho có Vĩnh Long), đội kiểm tra mại dâm Đồng Nai (kho có TP.HCM), thuốc biệt dược gốc đợt 2/2026 (kho có đợt 1) |

Không câu hỏi nào nêu số hiệu văn bản trong kho (kiểm bằng regex; chỉ có ngày tháng). Câu validity mô tả văn bản cũ bằng năm/chủ đề.

## Văn bản dùng (44 file; 7 file chưa xuất hiện trong bộ eval nào trước đây)
Cột "cũ" = số câu trong 25/v2/complex/holdout/holdout2 có ref tới văn bản đó. Với văn bản đã dùng, holdout3 hỏi Điều/Khoản/mục chưa từng làm gold và không lặp đoạn trích.

| số hiệu | file | câu holdout3 | cũ |
|---|---|---|---|
| `10/CT-UBND` | 10_CT-UBND_697137.docx | 1 | 2 |
| `10/VBHN-BXD` | 10_VBHN-BXD_697639.docx | 2 | 4 |
| `10/VBHN-BYT` | 10_VBHN-BYT_697851.docx | 1 | 2 |
| `11/VBHN-BXD` | 11_VBHN-BXD_697808.docx | 3 | 4 |
| `110/TB-VPCP` | 110_TB-VPCP_696889.docx | 1 | 1 |
| `12/2026/TT-BCT` | 12_2026_TT-BCT_697275.docx | 1 | 2 |
| `12/VBHN-BXD` | 12_VBHN-BXD_697641.docx | 2 | 3 |
| `13/VBHN-BXD` | 13_VBHN-BXD_697807.docx | 1 | 6 |
| `1314/QĐ-UBND` | 1314_QD-UBND_697062.docx | 1 | 2 |
| `1377/QĐ-UBND` | 1377_QD-UBND_697115.docx | 1 | 1 |
| `142/QĐ-QLD` | 142_QD-QLD_697598.docx | 1 | 2 |
| `17/2026/TT-BNNMT` | 17_2026_TT-BNNMT_697173.docx | 2 | 1 |
| `1781/KH-SGDĐT` | 1781_KH-SGDDT_696503.docx | 1 | 0 |
| `1784/QĐ-BKHCN` | 1784_QD-BKHCN_697599.docx | 1 | 1 |
| `19/2026/QĐ-UBND` | 19_2026_QD-UBND_697302.docx | 1 | 2 |
| `20/2026/QĐ-UBND` | 20_2026_QD-UBND_697303.docx | 1 | 1 |
| `20/CĐ-TTg` | 20_CD-TTg_696608.docx | 1 | 0 |
| `21/CĐ-TTg` | 21_CD-TTg_697267.docx | 1 | 1 |
| `22/CĐ-TTg` | 22_CD-TTg_697457.docx | 1 | 1 |
| `23/CĐ-TTg` | 23_CD-TTg_697827.docx | 1 | 1 |
| `28/VBHN-VPQH` | 28_VBHN-VPQH_697698.docx | 1 | 5 |
| `29/VBHN-VPQH` | 29_VBHN-VPQH_697699.docx | 1 | 6 |
| `34/NQ-CP` | 34_NQ-CP_696607.docx | 1 | 0 |
| `405/QĐ-BCT` | 405_QD-BCT_697548.docx | 1 | 1 |
| `426/QĐ-TTg` | 426_QD-TTg_697322.docx | 1 | 3 |
| `427/QĐ-TTg` | 427_QD-TTg_697323.docx | 1 | 4 |
| `441/QĐ-TTg` | 441_QD-TTg_697855.docx | 1 | 0 |
| `447/QĐ-BCT` | 447_QD-BCT_697723.docx | 1 | 1 |
| `478/QĐ-BTC` | 478_QD-BTC_697972.docx | 1 | 1 |
| `48/VBHN-VPQH` | 48_VBHN-VPQH_697845.docx | 1 | 5 |
| `49/VBHN-VPQH` | 49_VBHN-VPQH_697844.docx | 1 | 7 |
| `499/QĐ-BGDĐT` | 499_QD-BGDDT_696563.docx | 1 | 0 |
| `58/KH-UBND` | 58_KH-UBND_697061.docx | 1 | 0 |
| `580/QĐ-BYT` | 580_QD-BYT_696826.docx | 1 | 1 |
| `71/2026/NĐ-CP` | 71_2026_ND-CP_697024.docx | 1 | 3 |
| `73/2026/NĐ-CP` | 73_2026_ND-CP_697216.docx | 2 | 6 |
| `74/2026/NĐ-CP` | 74_2026_ND-CP_697543.docx | 2 | 4 |
| `75/2026/NĐ-CP` | 75_2026_ND-CP_697838.docx | 2 | 4 |
| `779/QĐ-UBND` | 779_QD-UBND_697078.docx | 1 | 1 |
| `78/KH-UBND` | 78_KH-UBND_696839.docx | 1 | 1 |
| `814/QĐ-BNNMT` | 814_QD-BNNMT_697544.docx | 1 | 1 |
| `972/QĐ-UBND` | 972_QD-UBND_696841.docx | 1 | 2 |
| `98/TB-VPCP` | 98_TB-VPCP_696625.docx | 1 | 0 |
| `99/TB-VPCP` | 99_TB-VPCP_696626.docx | 1 | 1 |

## Quy ước nhãn (giống holdout2)
- VBHN: trích chính VBHN (số hiệu VBHN + Điều/Khoản/Điểm theo VBHN).
- Bảng/phụ lục: `article` = Điều ban hành phụ lục (Điều 1), thêm `appendix`/`row`.
- Văn bản không có Điều (Công điện, Chỉ thị, Thông báo, Kế hoạch UBND/Sở): `article` = "", thêm `section`; score.py coi là đích cấp văn bản.
- Kế hoạch kèm theo QĐ: `article` = "Điều 1" + `section`. Quy chế/Quy trình kèm theo QĐ: `article` = Điều của Quy chế/Quy trình (h3_mh_05, h3_md_03); riêng h3_vr_03/04/05 là Điều 2 của QĐ ban hành (ghi trong `note`).

## Kiểm chứng (đã chạy thật)
- `verify_holdout3.py --build`: **48/48 PASS**; **119/119 đoạn trích có nguyên văn trong đúng file nguồn**, mọi file nguồn góp ≥ 1 đoạn; kiểm Điều 119/119 (95 khớp Điều gold tự động, 24 trong phụ lục/kế hoạch kèm theo nên bỏ qua); kiểm Khoản/Điểm lần 2: 0 lệch, mọi ref gold có Khoản đều có đoạn trích nằm đúng Khoản; 0 ref gold trùng ref cũ; 0 đoạn trùng (cùng văn bản) với 5 bộ cũ; 0 câu hỏi trùng nguyên văn.
  - Trong lúc viết, lần chạy đầu bắt được 4 lỗi và đã sửa: 2 đoạn trích nằm ở Điều khác (câu chữ giống nhau giữa Điều 30 và 53 Luật Khiếu nại; Điều 3 và 43 NĐ năng lượng nguyên tử), 2 đoạn trùng holdout/holdout2 (giờ bán xăng dầu Sơn La; mốc APEC sân bay Gia Bình).
- Unanswerable 6/6: mọi từ khóa `absent` xuất hiện ở 0/108 file; từ khóa `near` có trong đúng file gần giống.
- score.py với dự đoán = gold (cited_refs = retrieved_refs = expected_context_refs; unanswerable thì cited rỗng):
  ```
  python scripts/eval/score.py --gold data/eval/holdout3_blind.jsonl --pred <oracle.jsonl>
  ```
  Kết quả: mọi `cite_doc*_any/_cov` = 1.000 ở mọi category, `abstain_no_cite` = 1.000, `recall@10_doc` = `recall@10_doc_art` = 1.000, không thiếu id. `recall@1`/`recall@3` < 1 ở câu có nhiều đích là do cách tính, không phải lỗi format.

## Hạn chế
- Một người viết, chưa có người thứ hai rà. Script chứng minh đoạn trích có thật và nằm đúng Điều/Khoản/Điểm, **không** chứng minh `ground_truth` đúng và đủ.
- 24/119 đoạn nằm trong phụ lục/kế hoạch kèm theo nên không kiểm Điều/Khoản tự động; với văn bản không có Điều, "Khoản" tìm thấy chỉ là số mục gần nhất.
- Bảng trong docx bị làm phẳng thành từng ô một dòng; h3_ta_03 (bảng đường tỉnh) đọc số theo thứ tự cột, nên hệ thống cần hiểu cấu trúc bảng.
- h3_md_04/05/07/08 nối các văn bản cùng thời điểm, cùng cơ quan nhưng không dẫn chiếu nhau; là câu hỏi ghép.
- h3_mh_10: không gắn với quy tắc mức phạt tổ chức/cá nhân (Điều 4 đã làm gold ở bộ cũ); ground_truth chỉ nêu khung tiền phạt của Điều 43.
- Câu unanswerable chỉ được chứng minh bằng grep từ khóa.
- Kiểm trùng chỉ so ref gold, đoạn trích cùng văn bản và câu hỏi nguyên văn; không bắt được câu cùng ý nhưng khác chữ (vd. h3_md_03 cùng chủ đề kiểm tra hộ kinh doanh với cx_md_03 nhưng hỏi Điều khác).
