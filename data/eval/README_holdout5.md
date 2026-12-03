# holdout5_blind (bộ holdout mù thứ năm)

File: `holdout5_blind.jsonl` (100 câu, id `h5_*`). Chỉ dùng để kiểm hệ thống **sau khi** thiết kế xong, không dùng để tinh chỉnh.
Cùng format với `holdout4_blind.jsonl`: `id, category, question, ground_truth, reference, expected_context_refs, source_excerpt, source_file` (+ `note` nếu có). Unanswerable: `expected_context_refs: []`, `unanswerable: true`, `verify_keywords {absent, near}`. Paraphrase có `synonym_pairs` = `[cụm trong câu hỏi, cụm tương ứng trong văn bản]`. Mới ở bộ này: câu `multi_doc` có `md_kind` (`3+` = cần ≥ 3 văn bản; `main+amend` = văn bản chính + văn bản sửa đổi/hướng dẫn/thực hiện; `pair` = hai văn bản cùng chủ đề, không dẫn chiếu nhau).

## Cách tạo
- Người viết chỉ đọc `data/raw/*.docx` (qua `scripts/eval/extract.py`), các README eval, các `.jsonl` trong `data/eval/` (học format, tránh trùng) và `scripts/eval/` (items/verify holdout4, `score.py`). **Không** đọc `experiments/`, `docs/`; không gọi API ngoài/LLM nào. Câu hỏi, đáp án viết tay từ văn bản gốc (một người viết, có bị ngắt giữa chừng do giới hạn API rồi viết tiếp từ trạng thái file trên đĩa).
- Nguồn: `scripts/eval/items_holdout5.py`. Build + kiểm: `python scripts/eval/verify_holdout5.py --build`, sinh `holdout5_blind.jsonl`, `verify_report_holdout5.txt`, `holdout5_evidence.jsonl`.
- `verify_holdout5.py` sao từ `verify_holdout4.py`, giữ mọi kiểm cũ (đoạn trích nguyên văn đúng file; đúng Điều; kiểm lần 2 Khoản/Điểm; không trùng ref gold Điều+Khoản / đoạn trích cùng văn bản / câu hỏi nguyên văn với bộ cũ; unanswerable grep 0/108 file; không nêu số hiệu văn bản; ≤ 4 câu/văn bản) và thêm:
  - bộ cũ dùng để kiểm trùng gồm **7 bộ**: 25, v2, complex, holdout, holdout2, holdout3, holdout4 (326 câu);
  - id `h5_`, tổng 100, đúng phân bố; **mọi** câu paraphrase phải có `synonym_pairs` hợp lệ;
  - **đo trùng từ khóa** của câu paraphrase với toàn văn Điều gold (hàm `overlap()`): tách âm tiết, bỏ stopword và số; `unigram` = tỉ lệ âm tiết nội dung của câu hỏi có trong Điều gold, `bigram` = tỉ lệ cặp âm tiết liền kề (đều là từ nội dung) của câu hỏi có trong Điều gold. Ngưỡng "gần như không trùng từ khóa": bigram ≤ 0,20; yêu cầu ≥ 12 câu đạt;
  - `md_kind` bắt buộc cho multi_doc; ≥ 8 câu `3+`/`main+amend`; câu `3+` phải có ≥ 3 văn bản nguồn.

## Phân bố
| category | số câu |
|---|---|
| single | 16 |
| paraphrase | 18 (18/18 có `synonym_pairs`) |
| multi_hop | 20 (cùng văn bản, ≥ 2 Điều hoặc Khoản dẫn chiếu) |
| multi_doc | 20: `3+` 5 câu (md_02, 04, 05, 06, 08), `main+amend` 4 câu (md_01, 03, 07, 17), `pair` 11 câu |
| table_appendix | 8 (danh mục thuốc biệt dược gốc, bảng tương quan mã thống kê hải quan, biểu thuế xăng dầu ×3, danh mục báo cáo bị bãi bỏ, danh sách dự án ưu tiên xăng dầu Sơn La) |
| validity_reasoning | 10 (bãi bỏ thông tư BCT, chuyển tiếp xử phạt NLNT, tài sản thủy lợi, NOXH, tự chủ kinh phí, thuế nhà thầu, quy hoạch, tiếp tục áp dụng nghị định, bồi thường TP.HCM, hồ sơ miễn giảm tiền sử dụng đất) |
| unanswerable | 8 (khác địa phương/đơn vị: bồi thường Cần Thơ, Quỹ PCTT TP.HCM, BV Quân y 175, đất tôn giáo An Giang, Đội 178 Hà Nội, xử phạt hàng không, TTDL Hải Phòng, dịch thủy sản Cà Mau) |

`main+amend` gồm: Kế hoạch CĐS năm 2026 của Bộ Công Thương thực hiện Kế hoạch 2026–2030 (md_01); QĐ tỉnh Vĩnh Long công bố bãi bỏ TTHC theo QĐ công bố của Bộ Y tế/TT 03/2026 (md_03); Nghị quyết tiếp tục áp dụng nghị định cũ + nghị định hướng dẫn mới Luật NSNN (md_07); Kế hoạch ODA + Nghị quyết tiếp tục áp dụng NĐ về ODA (md_17). Câu `3+` md_02 (2 QĐ Bộ Y tế + QĐ Lai Châu, cùng căn cứ TT 03/2026) và md_04 (3 nghị định xử phạt, 2 là nghị định sửa đổi) có liên hệ pháp lý thật; md_05, md_06, md_08 là câu **ghép** ≥ 3 văn bản cùng chủ thể (kết luận của Chính phủ; Bộ KH&CN; tỉnh Vĩnh Long), không dẫn chiếu nhau.

## Paraphrase: tỉ lệ trùng từ khóa (đo thật bằng verify)
13/18 câu có bigram ≤ 0,20 (≥ 12 theo yêu cầu); trung bình unigram 0,49, bigram 0,19. 5 câu không đạt ngưỡng: h5_pa_10 (0,22), h5_pa_12 (0,46), h5_pa_14 (0,61), h5_pa_16 (0,25), h5_pa_17 (0,27). Với pa_12 và pa_14 con số bị thổi phồng vì "Điều gold" lấy cả khối dài (5,8k và 18k ký tự) nên gần như từ nào cũng có mặt. Unigram cao (~0,4–0,6) ở mọi câu vì âm tiết tiếng Việt đơn lẻ rất phổ biến; bigram là thước đo chính. Chi tiết từng câu trong `verify_report_holdout5.txt`.

## Văn bản dùng: 61 file
11 văn bản dùng đủ 4 câu (10/2026/NQ-CP, 11/2026/QĐ-UBND, 11/VBHN-BXD, 12/VBHN-BXD, 13/VBHN-BXD, 28/29/33/49 VBHN-VPQH, 71 và 74/2026/NĐ-CP); còn lại 1–3 câu. Bảng đầy đủ: chạy verify (dòng `documents covered`) hoặc đếm `source_file` trong jsonl. Như holdout4, gần như mọi văn bản đã xuất hiện ở bộ cũ; tính mới ở mức Điều/Khoản/đoạn trích.

## Kiểm chứng (đã chạy thật)
- `verify_holdout5.py --build`: **100/100 PASS**, kiểm toàn cục PASS. 228/228 đoạn trích có nguyên văn trong đúng file; kiểm Điều 228/228 (50 nằm trong phụ lục/văn bản kèm theo nên bỏ qua kiểm Điều tự động); 0 lệch Khoản/Điểm; 0 ref gold trùng 7 bộ cũ; 0 đoạn trích trùng (cùng văn bản); 0 câu hỏi trùng nguyên văn; 0 câu hỏi chứa số hiệu văn bản.
- Unanswerable 8/8: mọi từ khóa `absent` có ở 0/108 file; `near` có ở văn bản gần giống.
- Oracle `score.py` (cited = retrieved = gold; unanswerable cited rỗng): mọi `cite_doc*_any/_cov` = 1.000 ở mọi category và ALL (n=92), `abstain_no_cite` = 1.000 (n=8), `recall@10_doc` = `recall@10_doc_art` = 1.000.
- Trong lúc viết, các lần chạy verify bắt được và đã sửa: 3 câu dùng Điều/Khoản đã là gold ở bộ cũ (Luật Đường bộ Điều 59; Luật GDQP-AN Điều 15/18; Điều 3 TT bãi bỏ BCT, Điều 31 k3 NĐ thủy lợi) → thay câu/ref; 14 đoạn trích trùng bộ cũ (chủ yếu multi_doc về Công an cấp xã, GRDP Đà Nẵng, cao tốc/Gia Bình, an ninh mạng, người cao tuổi, bệnh án điện tử, thiên tai, dự án ưu tiên Sơn La) → **viết lại câu hỏi sang nội dung khác** chứ không chỉ đổi đoạn trích; vài đoạn trích bị tìm thấy ở Điều khác (chuỗi lặp lại) → dùng đoạn dài/duy nhất hơn; 1 câu (13/VBHN-BXD) bị bỏ vì vượt 4 câu/văn bản.

## Lượt rà thứ hai ground_truth (đối chiếu đoạn trích)
Đã rà lại toàn bộ 100 ground_truth so với đoạn trích/văn bản; **sửa 4 câu**: h5_ta_03 (bỏ ghi chú "bổ sung vào biểu nhập khẩu" vì trong bảng làm phẳng không chắc thuộc dòng thịt lợn), h5_md_15 (câu hỏi + đáp án: không khẳng định loại báo cáo, chỉ nói "báo cáo định kỳ theo Kế hoạch"), h5_pa_15 (bỏ ý điểm a không có trong refs), cùng một số sửa trước đó trong lượt viết (h5_vr_01 bỏ ngày hiệu lực vì Điều 3 đã là gold cũ; h5_vr_06 bỏ câu ghi chú thừa).

## Hạn chế
- Một người viết, không có người thứ hai rà. Verify chứng minh đoạn trích có thật và nằm đúng Điều/Khoản, **không** chứng minh ground_truth đúng và đủ; nhiều chi tiết trong ground_truth (danh sách đầy đủ trường hợp, thời hạn phụ) không có đoạn trích riêng.
- Kho đã bị 7 bộ cũ khai thác gần hết: 11/20 câu multi_doc là `pair`/câu ghép; 3 trong 5 câu `3+` là ghép chủ đề, chỉ 2 câu `3+` + 4 câu `main+amend` có quan hệ pháp lý thật (tổng 9 câu đạt ngưỡng ≥ 8 theo định nghĩa trong verify). Một số câu ghép (md_05, md_08, md_16, md_20) khá gượng so với câu hỏi người dùng thật.
- Kiểm trùng chỉ ở mức ref/đoạn trích/câu hỏi nguyên văn; không bắt được câu cùng ý khác chữ. Biết chắc vài câu gần chủ đề câu cũ: h5_md_02/md_03 (TTHC quảng cáo bị bãi bỏ theo TT 03/2026 — khác thủ tục, khác mã so với cx_md_01/cx_md_06), h5_md_04 (thẩm quyền phạt của công an trong 3 nghị định — cùng dạng với h4_md_04 nhưng chức danh khác), h5_ta_07 (danh sách dự án ưu tiên Sơn La — khác mục so với ho_ta_04), h5_md_07/md_17 (Nghị quyết tiếp tục áp dụng — khác dòng so với ho_md_02).
- Câu bảng: bảng docx bị làm phẳng, giá trị (thuế suất, số đăng ký) đọc theo thứ tự ô; 50 đoạn nằm trong phụ lục/văn bản kèm theo không được kiểm Điều tự động. Ref của phụ lục/mục (có `appendix`/`section`) không bị kiểm trùng ref với bộ cũ (giữ quy ước holdout4).
- Đo trùng từ khóa là xấp xỉ (âm tiết, không tách từ); khối "Điều gold" có thể lấy dư khi văn bản có nhiều khối cùng số Điều.
- Unanswerable chỉ chứng minh bằng grep từ khóa.
