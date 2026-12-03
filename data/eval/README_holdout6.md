# holdout6_blind (bộ holdout mù thứ sáu)

File: `holdout6_blind.jsonl` (100 câu, id `h6_*`). Chỉ dùng để kiểm hệ thống **sau khi** thiết kế xong, không dùng để tinh chỉnh.
Cùng format với `holdout5_blind.jsonl`: `id, category, question, ground_truth, reference, expected_context_refs, source_excerpt, source_file` (+ `note` nếu có). Unanswerable: `expected_context_refs: []`, `unanswerable: true`, `verify_keywords {absent, near}`. Paraphrase có `synonym_pairs` = `[cụm trong câu hỏi, cụm tương ứng trong văn bản]`. Multi_doc có `md_kind` (`3+` = cần ≥ 3 văn bản; `main+amend` = văn bản chính + văn bản sửa đổi/hướng dẫn/thực hiện; `pair` = hai văn bản cùng chủ đề).

## Cách tạo
- Người viết chỉ đọc `data/raw/*.docx` (qua `scripts/eval/extract.py`), README eval, các `.jsonl` trong `data/eval/` (học format, tránh trùng) và `scripts/eval/` (items/verify holdout5, `score.py`). **Không** đọc `experiments/`, `docs/`; không gọi API ngoài/LLM nào. Câu hỏi, đáp án viết tay từ văn bản gốc (một người viết; bị ngắt một lần do giới hạn API rồi viết tiếp từ trạng thái file trên đĩa).
- Nguồn: `scripts/eval/items_holdout6.py`. Build + kiểm: `python scripts/eval/verify_holdout6.py --build`, sinh `holdout6_blind.jsonl`, `verify_report_holdout6.txt`, `holdout6_evidence.jsonl`.
- `verify_holdout6.py` sao từ `verify_holdout5.py`, giữ nguyên mọi kiểm của holdout5 (đoạn trích nguyên văn đúng file; đúng Điều; kiểm Khoản/Điểm; không trùng ref gold / đoạn trích cùng văn bản / câu hỏi nguyên văn với bộ cũ; unanswerable grep 0/108 file; không nêu số hiệu văn bản trong câu hỏi; ≤ 4 câu/văn bản; đúng phân bố; paraphrase đủ `synonym_pairs`, ≥ 12 câu bigram ≤ 0,20; `md_kind` bắt buộc, ≥ 8 câu `3+`/`main+amend`, câu `3+` có ≥ 3 văn bản). Chỉ đổi:
  - bộ cũ để kiểm trùng gồm **8 bộ**: 25, v2, complex, holdout, holdout2, holdout3, holdout4, **holdout5** (426 câu);
  - id bắt buộc tiền tố `h6_`.

## Phân bố
| category | số câu |
|---|---|
| single | 16 |
| paraphrase | 18 (18/18 có `synonym_pairs`) |
| multi_hop | 20 (cùng văn bản, ≥ 2 Điều hoặc ≥ 2 Khoản/mục, phần lớn có dẫn chiếu nội bộ) |
| multi_doc | 20: `3+` 5 câu (md_06, 07, 08, 09, 15), `main+amend` 4 câu (md_02, 04, 05, 10), `pair` 11 câu |
| table_appendix | 8 (giá DV Bệnh viện Quân y 110 ×2, xếp loại đường tỉnh Quảng Trị, tương quan mã thống kê hải quan ×2, thuốc biệt dược gốc Giotrif, quyết toán NSNN 2024 Bộ GD&ĐT, danh mục nghị định tiếp tục áp dụng) |
| validity_reasoning | 10 (Luật Khiếu nại Điều 17/18 sau Luật 136/2025; Luật Đường bộ Điều 8 sau Luật 118/2025; quy hoạch chung xã; Hội đồng GDQP-AN; chuyển tiếp TT thuế TNDN; chuyển tiếp tài sản thủy lợi; bãi bỏ Điều 4 NĐ 126/2021; Quy chế dân chủ BKHCN thay thế; Điều 4a NĐ 30/2013 bổ sung bởi NĐ 14/2026; Điều 3 TT phân cấp KCB bị bãi bỏ) |
| unanswerable | 8 (khác địa phương/đơn vị: Quỹ PCTT Đà Nẵng, TTDL Huế, BV Quân y 103, thoát nước Khánh Hòa, đất tôn giáo Đắk Lắk, xếp loại đường Nghệ An, kiểm tra ĐKKD Khánh Hòa, Quy chế dân chủ Bộ Y tế) |

Quan hệ pháp lý thật trong multi_doc mạnh: md_02 (NĐ ngành nghề kinh doanh có điều kiện hàng không – văn bản đã bãi bỏ/thay các điều của NĐ kinh doanh vận chuyển hàng không; thẩm quyền cấp phép nay là Bộ Xây dựng); md_04 (QĐ 658/QĐ-BYT công bố TTHC quy định tại TT 02/2026 – văn bản sửa TT phân cấp KCB = 10/VBHN-BYT); md_05 (QĐ 814/QĐ-BNNMT công bố TTHC theo TT 17/2026/TT-BNNMT); md_06 (3 nghị định hàng không cùng bị NĐ 14/2026 sửa); md_07 (NQ tiếp tục áp dụng NĐ 91/2018 + QĐ 440 công bố TTHC bảo lãnh + NĐ hướng dẫn Luật NSNN về vay, trả nợ); md_08 (TT 17/2026 + QĐ 814 + KH phòng chống dịch thủy sản TP.HCM); md_10 (KH CĐS 2026 của BCT căn cứ KH 2026–2030). md_09 (kinh phí 3 đề án/kế hoạch CĐS) và md_15 (quy trình nội bộ sau công bố TTHC ở Quảng Trị, Thanh Hóa) là câu **ghép** cùng chủ đề. md_03 (69/2026 + 76/2026 cùng dẫn chiếu Điều 28a, 28b NĐ 118/2021) và md_14 (hai TT thuế cùng gắn TT 80/2021) là `pair` có liên hệ thật; các `pair` còn lại (md_11–13, 16–20) là ghép chủ đề, vài câu khá gượng (md_13, md_16, md_18).

## Paraphrase: tỉ lệ trùng từ khóa (đo thật bằng verify)
12/18 câu có bigram ≤ 0,20 (đúng ngưỡng ≥ 12); trung bình unigram 0,37, bigram 0,13. 6 câu không đạt: h6_pa_02 (0,29), pa_11 (0,28), pa_13 (0,22), pa_14 (0,27), pa_16 (0,33), pa_17 (0,21). Chi tiết trong `verify_report_holdout6.txt`.

## Văn bản dùng: 49 file
Tối đa 4 câu/văn bản (13/VBHN-BXD, 28, 29, 33, 48, 49/VBHN-VPQH, 10 và 12/VBHN-BXD, 71/2026/NĐ-CP, 73/2026/NĐ-CP, 74/2026/NĐ-CP, 19/2026/QĐ-UBND, 20/2026/TT-BTC, 1314/QĐ-UBND…). Bảng đầy đủ: dòng `documents covered` trong verify hoặc đếm `source_file`.

## Kiểm chứng (đã chạy thật)
- `verify_holdout6.py --build`: **100/100 PASS**, kiểm toàn cục PASS. 229/229 đoạn trích có nguyên văn trong đúng file; kiểm Điều 229/229 (46 nằm trong phụ lục/văn bản kèm theo/chú thích nên bỏ qua kiểm Điều tự động); 0 lệch Khoản/Điểm; 0 ref gold trùng 8 bộ cũ; 0 đoạn trích trùng (cùng văn bản); 0 câu hỏi trùng nguyên văn; 0 câu hỏi chứa số hiệu văn bản.
- Unanswerable 8/8: mọi từ khóa `absent` có ở 0/108 file; `near` có ở 1 file.
- Oracle `score.py` (cited = retrieved = gold; unanswerable cited rỗng): mọi `cite_doc*_cov` = 1.000 ở mọi category và ALL (n=92), `abstain_no_cite` = 1.000 (n=8), `recall@10_doc` = `recall@10_doc_art` = 1.000; không thiếu id.
- Các lần chạy verify trong lúc viết bắt được và đã sửa: ref đã là gold ở bộ cũ (Luật Đường bộ Điều 60 k2, Luật QHĐTNT Điều 55, NĐ 73 Điều 23 k1, QĐ 19/2026 Điều 33 k2) → đổi sang Điều/Khoản khác; đoạn trích trùng bộ cũ (10/VBHN-BXD tỷ lệ vốn nước ngoài, danh mục TTHC 814, 658 trường hợp 1) → đổi đoạn/câu hỏi; đoạn trích bị tìm thấy ở Điều khác vì chuỗi lặp (Tố cáo Điều 64/65, mức phạt "đến 40.000.000/15.000.000 đồng", chi phí bảo trì thủy lợi) → dùng đoạn dài/duy nhất hơn; 1 từ khóa unanswerable ("thành phố Huế") có trong kho → bỏ; 1 câu paraphrase thiếu ngưỡng → viết lại câu hỏi.

## Lượt rà thứ hai ground_truth (đối chiếu đoạn trích)
Đã rà lại 100 ground_truth so với đoạn trích/văn bản; sửa: h6_ta_04/ta_05 (ghi rõ "mã số thống kê" đọc theo thứ tự ô của bảng làm phẳng, không chắc tên cột); h6_md_05 (bỏ mã TTHC vì Phần I ghi 1.003790 còn Phần II ghi 1.003361 – mâu thuẫn trong văn bản gốc, có `note`); h6_mh_06 (bỏ ý tỷ lệ vốn nước ngoài vì câu đó lặp y hệt ở Điều 16 và 17, không xác định được Điều); h6_pa_05 (bỏ ý xuất trình giấy tờ vì Khoản 2 đã là gold cũ); h6_mh_14, h6_vr_03 (bỏ ref Khoản không có đoạn trích riêng; nội dung vẫn đúng văn bản). Ghi chú quy ước: h6_vr_08 dùng Điều 2 của Quyết định ban hành (không phải Điều 2 của Quy chế); h6_md_14 có ref "Khoản 4" của TT 21/2026 = khoản 4 Điều 59 TT 80/2021 được thay bởi khoản 1 Điều 1 (verify đọc số khoản bên trong đoạn sửa đổi).

## Hạn chế
- Một người viết, không có người thứ hai rà. Verify chứng minh đoạn trích có thật và nằm đúng Điều/Khoản, **không** chứng minh ground_truth đúng và đủ; nhiều chi tiết (danh sách đầy đủ, thời hạn phụ) không có đoạn trích riêng.
- Vài nhận định trong ground_truth là suy luận từ văn bản (ví dụ "không còn đường huyện" ở h6_vr_02, "không còn cấp huyện" ở h6_vr_04, "không cộng dồn vốn" ở h6_mh_06).
- Kho đã bị 8 bộ cũ khai thác gần hết: 11/20 câu multi_doc là `pair`, phần nhiều là ghép chủ đề; md_09, md_15 là `3+` ghép. Một số câu dùng văn bản sửa đổi nghị định (69, 76/2026) có ref mức Điều của văn bản sửa đổi.
- Kiểm trùng chỉ ở mức ref/đoạn trích/câu hỏi nguyên văn; không bắt được câu cùng ý khác chữ. Biết chắc gần chủ đề bộ cũ: h6_md_02/md_06 (hàng không), h6_md_04/mh_18 (điều chỉnh giấy phép KCB, khác trường hợp với h2_vr_04/h4_md_01), h6_md_05/md_08 (nhập khẩu thủy sản sống, khác nội dung với cx_md_05/h3_md_10), h6_md_07/ta_08 (Danh mục NQ 10/2026, khác dòng so với ho_md_05/h5_md_17).
- Bảng docx bị làm phẳng, giá trị đọc theo thứ tự ô; 46 đoạn trong phụ lục/văn bản kèm theo/chú thích không được kiểm Điều tự động; ref có `appendix`/`section` không bị kiểm trùng ref với bộ cũ (giữ quy ước holdout4/5).
- Đo trùng từ khóa là xấp xỉ (âm tiết, không tách từ); paraphrase vừa đúng ngưỡng 12/18.
- Unanswerable chỉ chứng minh bằng grep từ khóa.
