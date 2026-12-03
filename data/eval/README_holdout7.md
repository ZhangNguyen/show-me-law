# holdout7_blind (bộ holdout mù thứ bảy)

File: `holdout7_blind.jsonl` (100 câu, id `h7_*`). Chỉ dùng để kiểm hệ thống **sau khi** thiết kế xong, không dùng để tinh chỉnh.
Cùng format với `holdout6_blind.jsonl`: `id, category, question, ground_truth, reference, expected_context_refs, source_excerpt, source_file` (+ `note` nếu có). Unanswerable: `expected_context_refs: []`, `unanswerable: true`, `verify_keywords {absent, near}`. Paraphrase có `synonym_pairs` = `[cụm trong câu hỏi, cụm tương ứng trong văn bản]`. Multi_doc có `md_kind` (`3+` = cần ≥ 3 văn bản; `main+amend` = văn bản chính + văn bản sửa đổi/hướng dẫn/thực hiện; `pair` = hai văn bản cùng chủ đề).

## Cách tạo
- Người viết chỉ đọc `data/raw/*.docx` (qua `scripts/eval/extract.py`), README eval, các `.jsonl` trong `data/eval/` (học format, tránh trùng) và `scripts/eval/` (items/verify holdout6, `score.py`). **Không** đọc `experiments/`, `docs/`; không gọi API ngoài/LLM nào. Câu hỏi, đáp án viết tay từ văn bản gốc (một người viết, một phiên).
- Nguồn: `scripts/eval/items_holdout7.py` (DOCS liệt kê cả 108 file; chỉ file có ref mới vào jsonl). Build + kiểm: `python scripts/eval/verify_holdout7.py --build`, sinh `holdout7_blind.jsonl`, `verify_report_holdout7.txt`, `holdout7_evidence.jsonl`.
- `verify_holdout7.py` sao từ `verify_holdout6.py`, giữ nguyên mọi kiểm của holdout6 (đoạn trích nguyên văn đúng file; đúng Điều; kiểm Khoản/Điểm; không trùng ref gold / đoạn trích cùng văn bản / câu hỏi nguyên văn với bộ cũ; unanswerable grep 0/108 file; không nêu số hiệu văn bản trong câu hỏi; ≤ 4 câu/văn bản; đúng phân bố; paraphrase đủ `synonym_pairs`, ≥ 12 câu bigram ≤ 0,20; `md_kind` bắt buộc, ≥ 8 câu `3+`/`main+amend`, câu `3+` có ≥ 3 văn bản). Chỉ đổi:
  - bộ cũ để kiểm trùng gồm **9 bộ**: 25, v2, complex, holdout, holdout2, holdout3, holdout4, holdout5, **holdout6** (526 câu);
  - id bắt buộc tiền tố `h7_`.

## Phân bố
| category | số câu |
|---|---|
| single | 16 |
| paraphrase | 18 (18/18 có `synonym_pairs`) |
| multi_hop | 20 (cùng văn bản, ≥ 2 Điều hoặc ≥ 2 Khoản/mục) |
| multi_doc | 20: `3+` 4 câu (md_01, 08, 09, 12), `main+amend` 4 câu (md_04, 05, 10, 11), `pair` 12 câu |
| table_appendix | 8 (giá DV Bệnh viện Quân y 110 ×2, thuế NK ưu đãi xăng dầu, định mức bàn ghế tiếp khách theo QĐ máy móc 2026, xếp loại ĐT 558C Quảng Trị, danh sách dự án ưu tiên xăng dầu Sơn La, thuốc Firazyr, NĐ 109/2022 trong danh mục tiếp tục áp dụng) |
| validity_reasoning | 10 (Luật QHĐTNT Điều 4 và Điều 30 sau Luật 144/2025; TT BCT bãi bỏ TT 16/2023 và 33/2015; Lai Châu bãi bỏ 17 QĐ; Luật GDQP-AN Điều 37/38 sau Luật 98/2025; NĐ 30/2013 Điều 6, 7 bị bãi bỏ bởi NĐ 92/2016; Quảng Trị bãi bỏ QĐ Quảng Bình cũ; BKHCN bãi bỏ QĐ đính chính; QĐ 15/2025 được bổ sung Điều 5a; NĐ PCCC sửa Điều 21) |
| unanswerable | 8 (khác địa phương/đơn vị/năm: Đội 178 Hà Nội, bồi thường Đà Nẵng, xăng dầu Điện Biên, ATGT trường học Hà Nội, CĐS Bộ Tài chính, dịch thủy sản Cần Thơ, người cao tuổi Quảng Ngãi, chống lãng phí BKHCN **năm 2025**) |

Câu nhiều vế được ưu tiên: phần lớn câu hỏi có 2–3 vế, mỗi vế có đoạn trích riêng (232 đoạn cho 92 câu có gold).

Quan hệ pháp lý trong multi_doc: md_04 (KH CĐS 2026 của BCT lập căn cứ chương trình 2026–2030); md_05 (nhiệm vụ QH chung Hải Phòng thực hiện Luật QHĐTNT); md_10 (TT 17/2026 sửa TT 25/2018 + QĐ 814 công bố TTHC tương ứng); md_11 (QĐ 658 công bố TTHC theo TT 02/2026 + thông tư phân cấp KCB 10/VBHN-BYT); md_09 (QĐ BYT công bố TTHC bãi bỏ → Lai Châu, Vĩnh Long công bố lại); md_01 (công điện xăng dầu + chỉ thị Sơn La + NĐ giảm thuế NK xăng dầu, cùng đợt điều hành); md_08 và md_12 là `3+` **ghép** cùng chủ đề (cảng hàng không; KCB/BHYT không in phim). Các `pair` phần lớn là ghép chủ đề; gượng: md_15 (tiết kiệm BKHCN + định mức máy móc), md_18 (mã TTHC Thanh Hóa + Quảng Trị), md_20 (dịch thủy sản + bệnh truyền nhiễm).

## Paraphrase: tỉ lệ trùng từ khóa (đo thật bằng verify)
12/18 câu có bigram ≤ 0,20 (đúng ngưỡng ≥ 12); trung bình unigram 0,46, bigram 0,18. 6 câu không đạt: h7_pa_01 (0,28), pa_04 (0,30), pa_08 (0,39), pa_12 (0,33), pa_16 (0,28), pa_18 (0,24). Chi tiết trong `verify_report_holdout7.txt`.

## Văn bản dùng: 71 file
Tối đa 4 câu/văn bản; 6 văn bản ở mức 4 (13/VBHN-BXD, 28, 29, 33, 49/VBHN-VPQH, 11/2026/QĐ-UBND). Bảng đầy đủ: dòng `documents covered` trong verify hoặc đếm `source_file`.

## Kiểm chứng (đã chạy thật)
- `verify_holdout7.py --build`: **100/100 PASS**, kiểm toàn cục PASS. 232/232 đoạn trích có nguyên văn trong đúng file; kiểm Điều 232/232 (56 nằm trong phụ lục/văn bản kèm theo/chú thích nên bỏ qua kiểm Điều tự động); 0 lệch Khoản/Điểm; 0 ref gold trùng 9 bộ cũ; 0 đoạn trích trùng (cùng văn bản); 0 câu hỏi trùng nguyên văn; 0 câu hỏi chứa số hiệu văn bản.
- Unanswerable 8/8: mọi từ khóa `absent` có ở 0/108 file; `near` có ở 1 file (riêng CĐS Bộ Công Thương ở 2 file).
- Oracle `score.py` (cited = retrieved = gold; unanswerable cited rỗng): mọi `cite_doc*_cov` = 1.000 ở mọi category và ALL (n=92), `abstain_no_cite` = 1.000 (n=8), `recall@10_doc` = `recall@10_doc_art` = 1.000; không thiếu id. (recall@1 < 1 ở câu có nhiều ref là do oracle chỉ đặt 1 ref ở hạng 1, không phải lỗi.)
- Các lần chạy verify trong lúc viết bắt được và đã sửa: ref đã là gold ở bộ cũ (Luật Tố cáo Điều 38 K1–2, Điều 40; NĐ 75 Điều 10 K1; Vĩnh Long thoát nước Điều 18, 19 K2; Đội 178 Điều 5 K3; Quy chế dân chủ BKHCN Điều 9) → đổi sang Khoản/Điều khác; đoạn trích trùng bộ cũ (bảng giá BV110 “bơm hóa chất bàng quang”, condensate, danh sách trường nội trú Sơn La, Eliquis 2,5mg, mạng lưới 500 tư vấn viên DNNVV, nội dung thông báo bay) → đổi dòng/đoạn; đoạn trích bị tìm thấy ở Điều khác vì câu lặp (Luật QHĐTNT “quy hoạch chi tiết … hết hiệu lực” lặp ở Điều 26/30/33; “Cục Phòng bệnh” xuất hiện ở phần căn cứ trước Điều 1) → dùng đoạn duy nhất.

## Lượt rà thứ hai ground_truth (đối chiếu đoạn trích)
Đã rà lại 100 ground_truth so với đoạn trích/văn bản; sửa: h7_mh_08 (mức phạt 1–2 triệu ở Điều 5 NĐ 71/2026 là mức cho cá nhân theo Điều 4 khoản 2, tổ chức gấp đôi – ghi rõ thay cho câu suy diễn cũ); h7_vr_08 (bỏ chú thích nội bộ, thêm `note` vì khoản 2 đã là gold cũ); h7_mh_18 (bỏ vế “500 tư vấn viên” vì đoạn trích đã trùng bộ cũ). Quy ước: h7_pa_14 đọc số khoản bên trong Điều 18 được thay thế (nằm trong Điều 10 NĐ sửa đổi 76/2026); h7_vr_07, h7_vr_08 có `note` vì một khoản liên quan đã là gold cũ nên không đưa vào refs; h7_vr_09 chỉ trích dòng “Bổ sung Điều 5a…” (nội dung Điều 5a không có đoạn trích riêng); các câu bảng ghi “đọc theo thứ tự ô của bảng”.

## Hạn chế
- Một người viết, không có người thứ hai rà. Verify chứng minh đoạn trích có thật và nằm đúng Điều/Khoản, **không** chứng minh ground_truth đúng và đủ; nhiều chi tiết (danh sách đầy đủ, ngày hiệu lực văn bản bãi bỏ ở vr_03, vr_04, vr_08, vr_10) không có đoạn trích riêng vì Điều hiệu lực đã là gold cũ.
- Kho đã bị 9 bộ cũ khai thác rất sâu: 12/20 câu multi_doc là `pair` ghép chủ đề; hai câu `3+` (md_08, md_12) là ghép; md_09 dùng đoạn trích ngắn (mã TTHC, “Phòng bệnh Cục Phòng bệnh” nối hai ô bảng) vì phần lớn câu chữ đã bị bộ cũ dùng.
- Ref có `appendix`/`section` không bị kiểm trùng ref với bộ cũ (giữ quy ước holdout4–6); một số ref dạng này trỏ vào phần Kế hoạch/Đề án kèm theo QĐ có Điều 1 đã là gold cũ (ở mức Điều).
- Bảng docx bị làm phẳng, giá trị đọc theo thứ tự ô; 56 đoạn trong phụ lục/văn bản kèm theo/chú thích không được kiểm Điều tự động.
- Đo trùng từ khóa là xấp xỉ (âm tiết, không tách từ); paraphrase vừa đúng ngưỡng 12/18.
- Unanswerable chỉ chứng minh bằng grep từ khóa; un_08 khác **năm** (2025 so với 2026), hệ thống có thể trả lời nhầm bằng văn bản 2026 – đó là chủ ý.
- Kiểm trùng chỉ ở mức ref/đoạn trích/câu hỏi nguyên văn; không bắt được câu cùng ý khác chữ. Biết chắc gần chủ đề bộ cũ: h7_md_09 (TTHC quảng cáo bị bãi bỏ, khác mã/khác vế so với cx_md_01, cx_md_06, h5_md_02/03), h7_md_10 (nhập khẩu thủy sản sống, khác nội dung với h6_md_05/08), h7_md_11 (điều chỉnh giấy phép KCB – trường hợp 3, khác h6_md_04), h7_ta_01/02 (bảng giá BV110, khác dòng so với h6_ta_01/02), h7_md_04 (CĐS BCT, khác chỉ tiêu so với h6_md_10).
