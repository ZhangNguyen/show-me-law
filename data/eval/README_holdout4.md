# holdout4_blind (bộ holdout mù thứ tư)

File: `holdout4_blind.jsonl` (80 câu, id `h4_*`). Chỉ dùng để kiểm hệ thống **sau khi** thiết kế xong, không dùng để tinh chỉnh.
Cùng format với `holdout3_blind.jsonl`: `id, category, question, ground_truth, reference, expected_context_refs, source_excerpt, source_file` (+ `note` nếu có). Câu unanswerable có `expected_context_refs: []`, `unanswerable: true`, `verify_keywords {absent, near}`. Mới ở bộ này: câu `paraphrase` có thêm `synonym_pairs` = danh sách `[từ/cụm trong câu hỏi, cụm tương ứng trong văn bản]`.

## Cách tạo
- Người viết chỉ đọc `data/raw/*.docx` (qua `scripts/eval/extract.py`), các README eval, các `.jsonl` trong `data/eval/` (để học format và tránh trùng) và `scripts/eval/` (items/verify holdout3, `score.py`). **Không** đọc `experiments/`, `docs/`; không gọi API ngoài/LLM nào. Câu hỏi, đáp án do một người viết thủ công từ văn bản gốc.
- Nguồn: `scripts/eval/items_holdout4.py`. Build + kiểm: `python scripts/eval/verify_holdout4.py --build`, sinh ra:
  - `holdout4_blind.jsonl`
  - `verify_report_holdout4.txt` (kiểm từng câu, từng đoạn trích, kèm Điều/Khoản/Điểm tìm thấy, cặp đồng nghĩa)
  - `holdout4_evidence.jsonl` (mỗi dòng một đoạn trích nguyên văn: `id, doc_number, file, article_found, clause_found, point_found, zone, segment`)
- `verify_holdout4.py` sao từ `verify_holdout3.py`, giữ nguyên mọi kiểm cũ (đoạn trích nguyên văn trong đúng file; đúng Điều; kiểm lần 2 Khoản/Điểm; không trùng ref gold/đoạn trích/câu hỏi với bộ cũ; unanswerable grep 0/108 file) và thêm:
  - bộ cũ dùng để kiểm trùng gồm **6 bộ**: 25, v2, complex, holdout, holdout2, holdout3;
  - id phải có tiền tố `h4_`; số câu theo nhóm phải đúng phân bố bên dưới; tổng 80; không quá 4 câu trên một văn bản;
  - câu hỏi không được chứa mẫu số hiệu văn bản (regex `\b\d+/(\d{4}/)?[A-ZĐ]{2,}`);
  - `synonym_pairs`: từ phía câu hỏi phải có trong câu hỏi, từ phía văn bản phải có trong file nguồn của câu; ≥ 10 câu paraphrase phải có cặp.

## Phân bố
| category | số câu | ghi chú |
|---|---|---|
| single | 14 | 1 văn bản, 1 Điều (có thể ≥ 1 Khoản của cùng Điều): tuyên truyền viên GDQP-AN, vay tự xây nhà cho thuê (NOXH), thưởng bàn giao mặt bằng sớm (TP.HCM), điều chỉnh kinh phí tự chủ, ứng trước dự toán, đăng ký vốn đầu tư mở rộng (thuế TNDN), lưu camera TTDL Cần Thơ, cơ chế báo vi phạm của mạng xã hội, báo cáo năm cán bộ quân đội nghỉ hưu, kết luận kiểm tra ĐKKD Vĩnh Long, kỷ luật thành viên Đội 178, quyền của Ban Thanh tra nhân dân, chi phí đấu nối thoát nước, điều chỉnh giường bệnh viện tư |
| paraphrase | 16 | cả 16 câu có `synonym_pairs` (cách nói đời thường ↔ thuật ngữ văn bản), vd. "gửi hàng theo xe khách mà không đi cùng" ↔ "hàng hóa ký gửi", "đền" ↔ "bồi thường thiệt hại", "bị đuổi việc theo hình thức kỷ luật" ↔ "kỷ luật buộc thôi việc", "kiện tiếp lên cấp trên" ↔ "khiếu nại lần hai", "nhân viên công ty tư nhân" ↔ "người làm việc theo hợp đồng lao động", "máy chụp X-quang" ↔ "thiết bị bức xạ không gắn nguồn phóng xạ", "áo chì" ↔ "phương tiện bảo hộ cá nhân", "thiêu, gửi tro ở chùa" ↔ "hỏa táng, lưu giữ tro cốt", "chia thêm tiền" ↔ "thu nhập tăng thêm", "gõ sai mật khẩu" ↔ "đăng nhập không thành công" |
| multi_hop | 16 | cùng văn bản, cần ≥ 2 Điều hoặc Khoản dẫn chiếu nhau: Luật Đường bộ 18.5→18.2/3/4; Luật Khiếu nại 10→11a, 27→11.5; Luật Tố cáo 33→34, 50→47.3; Luật GDQP-AN 15→18.2; Luật QH đô thị-nông thôn 52+55; NĐ bình đẳng giới (Điều 11 mới: 3a→4a, 5c); QĐ bồi thường TP.HCM 23→22; Quy chế TTDL Cần Thơ 21→17; Bộ quy tắc ứng xử số 10.1c→8.2b; TT an điều dưỡng 9→3.2b; Quy trình kiểm tra ĐKKD 5+9; NĐ ngân sách 33→10; NĐ tự chủ kinh phí 5→6; TT phân cấp KCB 1.12b→2.12b |
| multi_doc | 16 | xem chi tiết dưới |
| table_appendix | 6 | thuế suất xăng RON 95 (phụ lục NĐ thuế), giá MRI sọ não không in phim (BV Quân y 110), TTHC chuyển quyền sở hữu tín chỉ các-bon, TTHC lấy ý kiến dự án ở bãi sông (đê điều), mã thống kê hàng thủy sản (hải quan), danh mục dự án nạo vét (Sông Tiền, Trần Đề) |
| validity_reasoning | 6 | chuyển tiếp lãi suất vay NOXH, chuyển tiếp chứng chỉ quy hoạch và quy hoạch đã duyệt, chuyển tiếp dự án cao tốc + Luật GTĐB 2008 hết hiệu lực, chuyển tiếp áp dụng NĐ xử phạt PCCC, 2 văn bản địa phương bị bãi bỏ (Lai Châu, Quảng Trị) |
| unanswerable | 6 | gần chủ đề nhưng khác đơn vị/địa phương/đối tượng: BV Quân y 103 (kho có 110), TTDL Đà Nẵng (kho có Cần Thơ), bồi thường mồ mả Hà Nội (kho có TP.HCM), đấu nối thoát nước Cần Thơ (kho có Vĩnh Long), an điều dưỡng sĩ quan Công an nghỉ hưu (kho có Quân đội), người cao tuổi Quảng Ngãi (kho có Quảng Trị) |

Multi_doc (16 câu):
- **≥ 3 văn bản (2 câu):** h4_md_04 (thẩm quyền phạt tiền của Chủ tịch UBND cấp xã trong 3 nghị định xử phạt: PCCC, năng lượng nguyên tử, bình đẳng giới — 2 trong 3 là nghị định sửa đổi); h4_md_11 (NĐ tự chủ kinh phí + QĐ TTg sửa đổi tiêu chuẩn máy móc, thiết bị + chương trình tiết kiệm Bộ KH&CN).
- **văn bản chính + văn bản hướng dẫn/áp dụng (4 câu):** h4_md_01 (TT phân cấp KCB bản hợp nhất + QĐ công bố TTHC theo TT sửa đổi), h4_md_15 (NĐ ngân sách dẫn "theo quy định của Bộ trưởng BTC" + TT BTC sửa đổi mức kinh phí ủy nhiệm thu), h4_md_02 (Luật GDQP-AN cho tính chi phí được trừ + TT thuế TNDN quy định hồ sơ), h4_md_03 (Luật QH đô thị-nông thôn + QĐ TTg phê duyệt nhiệm vụ QH chung Hải Phòng).
- Còn lại: h4_md_05 (công điện xăng dầu + NĐ thuế xăng dầu), h4_md_07 (chiến lược năng lượng nguyên tử + NĐ xử phạt), h4_md_08 (Luật Khiếu nại + Luật Tố cáo), h4_md_16 (QĐ bồi thường TP.HCM giới thiệu mua NOXH + NĐ NOXH vay NHCSXH), h4_md_09 (Quy chế Quỹ PCTT Hà Nội + TT thuế TNDN), h4_md_12 (Bộ quy tắc ứng xử số + NĐ xử phạt bình đẳng giới), và 4 câu **ghép** hai văn bản cùng chủ đề nhưng không dẫn chiếu nhau: h4_md_06 (PCCC), h4_md_10 (CSDL tài sản công), h4_md_13, h4_md_14 (hiệu lực các văn bản bị bãi bỏ ở hai nơi).

Không câu hỏi nào nêu số hiệu văn bản trong kho (kiểm bằng regex); multi_hop/multi_doc không nêu "theo Điều X và Điều Y". Câu validity mô tả văn bản cũ bằng năm/chủ đề.

## Văn bản dùng (40 file)
Tất cả 40 file đều **đã** xuất hiện ở ít nhất một bộ cũ (các bộ trước đã phủ gần hết kho), nên "ưu tiên văn bản chưa dùng" không đạt được ở mức văn bản; bộ này đạt ở mức **Điều/Khoản**: không ref gold nào (văn bản, Điều, Khoản) trùng ref của 6 bộ cũ, không đoạn trích nào trùng (cùng văn bản). Cột "cũ" = số câu trong 6 bộ cũ có ref tới văn bản đó.

| số hiệu | file | câu holdout4 | cũ |
|---|---|---|---|
| `11/2026/QĐ-UBND` | 11_2026_QD-UBND_697188.docx | 4 | 5 |
| `13/VBHN-BXD` | 13_VBHN-BXD_697807.docx | 4 | 7 |
| `20/2026/TT-BTC` | 20_2026_TT-BTC_672539.docx | 4 | 2 |
| `26/2026/QĐ-UBND` | 26_2026_QD-UBND_697648.docx | 4 | 3 |
| `28/VBHN-VPQH` | 28_VBHN-VPQH_697698.docx | 4 | 6 |
| `29/VBHN-VPQH` | 29_VBHN-VPQH_697699.docx | 4 | 7 |
| `33/VBHN-VPQH` | 33_VBHN-VPQH_697701.docx | 4 | 5 |
| `49/VBHN-VPQH` | 49_VBHN-VPQH_697844.docx | 4 | 8 |
| `69/2026/NĐ-CP` | 69_2026_ND-CP_697023.docx | 4 | 1 |
| `71/2026/NĐ-CP` | 71_2026_ND-CP_697024.docx | 4 | 4 |
| `75/2026/NĐ-CP` | 75_2026_ND-CP_697838.docx | 4 | 6 |
| `76/2026/NĐ-CP` | 76_2026_ND-CP_697837.docx | 4 | 2 |
| `10/VBHN-BYT` | 10_VBHN-BYT_697851.docx | 3 | 3 |
| `423/QĐ-BVHTTDL` | 423_QD-BVHTTDL_697114.docx | 3 | 6 |
| `48/VBHN-VPQH` | 48_VBHN-VPQH_697845.docx | 3 | 6 |
| `73/2026/NĐ-CP` | 73_2026_ND-CP_697216.docx | 3 | 8 |
| `17/2026/TT-BQP` | 17_2026_TT-BQP_697147.docx | 2 | 4 |
| `1709/QĐ-BKHCN` | 1709_QD-BKHCN_697318.docx | 2 | 1 |
| `1784/QĐ-BKHCN` | 1784_QD-BKHCN_697599.docx | 2 | 2 |
| `18/2026/QĐ-UBND` | 18_2026_QD-UBND_697601.docx | 2 | 1 |
| `19/2026/QĐ-UBND` | 19_2026_QD-UBND_697302.docx | 2 | 3 |
| `20/2026/QĐ-UBND` | 20_2026_QD-UBND_697303.docx | 2 | 2 |
| `72/2026/NĐ-CP` | 72_2026_ND-CP_696878.docx | 2 | 2 |
| `789/QĐ-UBND` | 789_QD-UBND_697082.docx | 2 | 1 |
| `10/2026/QĐ-TTg` | 10_2026_QD-TTg_697025.docx | 1 | 1 |
| `12/2026/TT-BCT` | 12_2026_TT-BCT_697275.docx | 1 | 3 |
| `1314/QĐ-UBND` | 1314_QD-UBND_697062.docx | 1 | 3 |
| `1767/QĐ-BKHCN` | 1767_QD-BKHCN_697547.docx | 1 | 1 |
| `21/2026/TT-BTC` | 21_2026_TT-BTС_697953.docx (chữ "С" trong tên file là Cyrillic) | 1 | 1 |
| `22/CĐ-TTg` | 22_CD-TTg_697457.docx | 1 | 2 |
| `331/QĐ-BXD` | 331_QD-BXD_697550.docx | 1 | 2 |
| `382/QĐ-CHQ` | 382_QD-CHQ_697643.docx | 1 | 2 |
| `423/QĐ-TTg` | 423_QD-TTg_697172.docx | 1 | 1 |
| `438/QĐ-TTg` | 438_QD-TTg_697854.docx | 1 | 3 |
| `563/QĐ-BYT` | 563_QD-BYT_696825.docx | 1 | 2 |
| `658/QĐ-BYT` | 658_QD-BYT_697809.docx | 1 | 1 |
| `74/2026/NĐ-CP` | 74_2026_ND-CP_697543.docx | 1 | 6 |
| `750/QĐ-BNNMT` | 750_QD-BNNMT_697178.docx | 1 | 1 |
| `846/QĐ-BNNMT` | 846_QD-BNNMT_697671.docx | 1 | 2 |
| `972/QĐ-UBND` | 972_QD-UBND_696841.docx | 1 | 3 |

## Quy ước nhãn (giống holdout3)
- VBHN: trích chính VBHN (số hiệu VBHN + Điều/Khoản/Điểm theo VBHN).
- Nghị định/Thông tư/QĐ **sửa đổi** (69, 76, 21/TT-BTC, 10/QĐ-TTg): `article` = Điều của văn bản sửa đổi (không phải Điều của văn bản gốc được sửa); thường để `clause` rỗng vì đánh số khoản bên trong đoạn trích dẫn của văn bản gốc khác với số khoản của văn bản sửa đổi.
- Bảng/phụ lục, TTHC công bố kèm QĐ: `article` = Điều ban hành phụ lục (Điều 1), thêm `appendix`/`row`.
- Văn bản không có Điều (Công điện): `article` = "", thêm `section`. Kế hoạch/Chương trình/Chiến lược kèm theo QĐ: `article` = "Điều 1" + `section`.
- Quy chế/Quy định/Quy trình/Bộ quy tắc kèm theo QĐ: `article` = Điều của văn bản kèm theo (ghi trong `note`).

## Kiểm chứng (đã chạy thật)
- `verify_holdout4.py --build`: **80/80 PASS**, kiểm toàn cục PASS (đúng phân bố, 80 câu, tối đa 4 câu/văn bản, 16/16 câu paraphrase có `synonym_pairs` hợp lệ).
  - **219/219 đoạn trích có nguyên văn trong đúng file nguồn**, mọi file nguồn góp ≥ 1 đoạn; kiểm Điều 219/219 (190 khớp Điều gold tự động, 29 nằm trong phụ lục/văn bản kèm theo nên bỏ qua); kiểm lần 2 Khoản/Điểm: 0 lệch; 0 ref gold trùng ref của 6 bộ cũ; 0 đoạn trùng (cùng văn bản) với 6 bộ cũ; 0 câu hỏi trùng nguyên văn (so với 246 câu cũ); 0 câu hỏi chứa số hiệu văn bản.
  - Trong lúc viết, các lần chạy đầu bắt được và đã sửa: 1 đoạn trích tìm thấy ở văn bản khác trong cùng câu ("Phạt tiền đến 15.000.000 đồng;" có ở cả NĐ PCCC và NĐ bình đẳng giới → đổi thứ tự file nguồn), 4 đoạn trùng bộ cũ (thẩm định cho vay lại ODA, mục tiêu NM điện hạt nhân Ninh Thuận, "bình dân học vụ số" Điện Biên, hạn rà soát 482 dự án trên Hệ thống 751). Bốn câu multi_doc chứa các đoạn đó cũng trùng ý câu hỏi cũ nên đã được thay bằng câu mới (không chỉ đổi đoạn trích).
- Unanswerable 6/6: mọi từ khóa `absent` xuất hiện ở 0/108 file; từ khóa `near` có trong đúng 1 file gần giống.
- score.py với dự đoán = gold (cited_refs = retrieved_refs = expected_context_refs; unanswerable thì cited rỗng):
  ```
  python scripts/eval/score.py --gold data/eval/holdout4_blind.jsonl --pred <oracle.jsonl>
  ```
  Kết quả: mọi `cite_doc*_any/_cov` = 1.000 ở mọi category và ALL (n=74), `abstain_no_cite` = 1.000 (n=6), `recall@10_doc` = `recall@10_doc_art` = 1.000, không thiếu id. `recall@1`/`recall@3` < 1 ở câu có nhiều đích là do cách tính, không phải lỗi format.

## Hạn chế
- Một người viết, chưa có người thứ hai rà. Script chứng minh đoạn trích có thật và nằm đúng Điều/Khoản/Điểm, **không** chứng minh `ground_truth` đúng và đủ; một số chi tiết trong ground_truth (vd. thời hiệu lần đầu 15 ngày ở h4_pa_03, tên Cục được phân cấp ở h4_mh_16, giá trị thuế suất/giá ở câu bảng) không có đoạn trích riêng.
- Không có văn bản nào "mới hoàn toàn" so với các bộ cũ; tính mới chỉ ở mức Điều/Khoản và đoạn trích. Kiểm trùng không bắt được câu cùng ý khác chữ ở Điều khác (đã tự rà các câu multi_doc với câu cũ cùng văn bản, nhưng không rà hết).
- `synonym_pairs` chỉ được kiểm là có mặt (câu hỏi/văn bản), **không** đo mức "gần như không trùng từ khóa" một cách định lượng; vài câu paraphrase vẫn giữ một số từ trùng với văn bản (vd. "trung tâm dữ liệu", "ban thanh tra nhân dân").
- 29/219 đoạn nằm trong phụ lục/văn bản kèm theo nên không kiểm Điều/Khoản tự động. Bảng trong docx bị làm phẳng thành từng ô một dòng; giá trị (thuế suất, giá, mã thống kê) đọc theo thứ tự ô, hệ thống cần hiểu cấu trúc bảng.
- Với nghị định sửa đổi, đánh số Khoản/Điểm bên trong phần trích dẫn văn bản gốc không được kiểm (gold để `clause` rỗng ở cấp Điều của văn bản sửa đổi).
- h4_pa_09 chỉ hỏi "khung phạt" vì quy tắc "mức phạt áp dụng cho cá nhân" (Điều 4 NĐ 71) đã làm gold ở bộ cũ; h4_md_09 coi Quỹ PCTT là "quỹ do Chính phủ quy định" là suy luận của người viết.
- 4 câu multi_doc là câu ghép (hai văn bản không dẫn chiếu nhau); chỉ 2 câu cần ≥ 3 văn bản, 4 câu thuộc dạng văn bản chính + hướng dẫn/áp dụng.
- Câu unanswerable chỉ được chứng minh bằng grep từ khóa.
