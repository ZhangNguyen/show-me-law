# 01 - Cấu trúc corpus văn bản pháp luật (data/raw, 108 .docx)

Phương pháp: python-docx KHÔNG cài; đọc word/document.xml bằng zipfile + strip tag (script ở scratchpad, ngoài data/). Thống kê bằng regex trên TOÀN BỘ 108 file (số liệu xấp xỉ); đọc tay đầu/cuối/cấu trúc ~12 file đại diện (NQ, QĐ-TTg, QĐ-UBND, TT, VBHN-BXD/BYT, TB, CT, CĐ, QĐ-BQP), chưa đủ 54 file.

## 1. Phân loại + tên file
Tên file: `{số}[_{năm}]_{LOẠI}-{CƠ QUAN}_{id}.docx`
- số: số thứ tự văn bản của cơ quan. năm: chỉ có ở một phần NQ/NĐ/TT/QĐ-UBND/QĐ-TTg (2026); VBHN, CT, CĐ, TB, KH và nhiều QĐ KHÔNG có năm trong tên (lấy từ header "Số: 10/2026/NQ-CP" hoặc ngày ban hành).
- LOẠI-CƠ QUAN = ký hiệu trong số hiệu: NQ-CP, ND-CP, QD-TTg, QD-UBND, QD-BYT, TT-BTC, VBHN-BXD, TB-VPCP, CD-TTg, CT-UBND, KH-UBND, HD-UBTVQH15... Tên file bỏ dấu (Đ->D) nên `QD`, `ND`, `CD`.
- id cuối (672539..697998): mã bài trên cổng nguồn (không có nghĩa pháp lý) - dùng làm khóa nguồn/dedupe. Số hiệu đầy đủ trong header dùng `/` (`10/2026/NQ-CP`, `13/VBHN-BXD`).

Đếm (theo ký hiệu loại): QĐ 60 (UBND tỉnh/TP, TTg, Bộ), VBHN 10, NQ-CP 8, TB 7, TT 7, NĐ 7, CĐ 4, KH 3, CT 1, HD 1. Toàn văn bản năm 2026 (VBHN hợp nhất tới 2026). Không có Luật gốc; VBHN-VPQH (28, 29, 33, 48, 49) là Luật hợp nhất.

## 2. Header
Khối chuẩn: [Cơ quan chủ quản/ban hành] / `-------` / CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM / Độc lập - Tự do - Hạnh phúc / `Số: ...` / `Địa danh, ngày D tháng M năm YYYY` / TÊN LOẠI (IN HOA) / trích yếu (IN HOA, 1-2 dòng).
- Quốc hiệu, "Số:", ngày tháng năm trong 1500 ký tự đầu: 108/108.
- Sau trích yếu: các dòng "Căn cứ ...;" (căn cứ pháp lý, chứa số hiệu -> `legal_basis`), "Theo đề nghị của...", câu ban hành.
- Cuối: "Nơi nhận:" + chữ ký (TM./KT./Q. + chức danh + tên) -> cắt khỏi nội dung embed.
- Ngày không thống nhất: "ngày 11 tháng 03 năm 2026" vs "ngày 10 tháng 3 năm 2026"; trong tham chiếu còn dạng "10/10/2025".
- CĐ: "THỦ TƯỚNG CHÍNH PHỦ điện:" + danh sách nơi nhận điện trước nội dung.

## 3. Phân cấp
Trên 108 file: ~85 file có "Điều N." (tổng 1162 Điều); "Chương" ở 21 file; "Mục" ở vài file (13_VBHN-BXD 17 mục, 1784_QD-BKHCN); "Phần" rất hiếm (1176_QD-BQP "PHẦN I/II" cho danh mục TTHC). Điểm a) b) ở ~68 file.
- Không có Điều: TB (7), CĐ (4), CT, KH (3) -> văn xuôi + đánh số La Mã / "1. 2." / gạch đầu dòng "-". Chunk theo đoạn/đề mục.
- NQ/NĐ/TT/QĐ: dùng Điều; NQ 2026 ngắn (4 Điều + Phụ lục danh mục).
- Định dạng: `Chương I` (dòng riêng, La Mã) + dòng sau là tên chương IN HOA; `Mục 1. TÊN` (cùng dòng); `Điều 2a. Tiêu đề` (hậu tố chữ cho Điều bổ sung; tiêu đề cùng dòng); Khoản `1.`; Điểm `a)` ... `đ)` (có đ); tiểu điểm `-` hoặc `a1)`. Không có heading style Word đáng tin -> phải regex theo dòng.
- Điều trùng số trong một file (13/108 file): QĐ ban hành "Quy định/Quy chế" kèm theo có Điều 1-3 của QĐ rồi Điều 1..N của văn bản đính kèm (vd 11_2026_QD-UBND; 20_2026_QD-UBND: 31 Điều nhưng 21 số khác nhau). Cần node văn bản con (parent = QĐ) để id Điều không đụng nhau.
- Văn bản sửa đổi: "Điều 1. Sửa đổi, bổ sung một số điều của ..." chứa các khoản "1. Sửa đổi khoản 2 Điều 5 như sau: ..." kèm nguyên văn điều khoản mới; trích dẫn "Điều N" có thể xuống dòng và bị nhận nhầm là Điều thật.
- Bảng: mọi file có >=2 bảng, nhưng 2 bảng đó là bố cục (header cơ quan|quốc hiệu, chữ ký). Bảng dữ liệu thật nhiều: 17_2026_TT-BNNMT 33, 20_2026_QD-UBND 27, 1563_HD-UBTVQH15 18, 10_VBHN-BXD 17, 17_2026_TT-BQP 11 (danh mục, biểu mẫu, bảng giá/mức hỗ trợ).
- Phụ lục: ~25 file có "PHỤ LỤC" (+ "DANH MỤC", "Mẫu số 01 Phụ lục"), thường ở cuối sau chữ ký; nội dung là bảng/biểu mẫu.

## 4. VBHN (văn bản hợp nhất)
- Số hiệu `NN/VBHN-<cơ quan>`; sau tên loại có dòng "Nghị định số 100/2024/NĐ-CP ngày ... được sửa đổi bởi:" + danh sách văn bản sửa đổi (số, ngày, hiệu lực) -> nguồn `amended_by`.
- Thân giữ Điều/Khoản của văn bản gốc; chú thích sửa đổi là số trong ngoặc vuông cuối dòng/tiêu đề: `Điều 2a. ...[3]`. Khối chú thích ở cuối: `[n] Điều này được bổ sung theo quy định tại khoản 2 Điều 1 Thông tư số 02/2026/TT-BYT ngày ... có hiệu lực từ ngày ...`. Cụm: "được sửa đổi, bổ sung / được bổ sung / được bãi bỏ / được thay thế theo quy định tại". 7/10 VBHN có 9-57 chú thích (text thường, không phải word/footnotes.xml; chỉ 13_VBHN-BXD có footnotes.xml).
- Cuối: "XÁC THỰC VĂN BẢN HỢP NHẤT" + chữ ký. Rất dài (13_VBHN-BXD 156k ký tự, 79 Điều).
- Điều bị bãi bỏ vẫn còn dòng tiêu đề/chú thích -> Điều rỗng.

## 5. Kích thước
- Ký tự/doc: min 1.563; p10 ~3.7k; median ~18.4k; mean ~31k; p90 ~76k; max ~169k (74_2026_ND-CP, 49_VBHN-VPQH, 13_VBHN-BXD, 33_VBHN-VPQH). Tổng ~3,37M ký tự. Từ/doc: median ~4k, max ~36k.
- Mỗi Điều (1162): median ~1.0k ký tự; p90 ~4.4k; p95 ~8.9k; max ~100k (Điều cuối bị dính cả phụ lục/bảng -> cần tách Phụ lục).
- Phần lớn Điều vừa một chunk; đuôi dài cần tách theo Khoản.

## 6. Tham chiếu chéo, sửa đổi, hiệu lực
- Tham chiếu: "khoản 4 Điều 103 Luật Đất đai", "Điều 1 của Nghị quyết này", "Nghị định số 100/2024/NĐ-CP ngày 26 tháng 7 năm 2024", "Luật số 63/2025/QH15", "Luật ... ngày 19 tháng 6 năm 2015" (luật cũ chỉ có tên + ngày). Số hiệu `N/YYYY/LOẠI-CQ` hoặc `N/LOẠI-CQ`; có khoảng trắng chèn lẫn ("NĐ- CP").
- 93/108 file có cụm sửa đổi/thay thế/bãi bỏ; 92/108 có "có hiệu lực". Điều "Hiệu lực thi hành" gần cuối ("kể từ ngày ký", "từ ngày 01 tháng 3 năm 2026"), kèm bãi bỏ/thay thế và điều khoản chuyển tiếp. NQ-CP 10/2026: "tiếp tục áp dụng" danh mục văn bản -> quan hệ riêng.
- Hiệu lực có thể từng phần (VBHN ghi hiệu lực riêng cho từng văn bản sửa đổi).
- TB/CĐ/CT/KH hay tham chiếu Thông báo/Công văn (Công văn không có file riêng trong corpus).

## 7. Vấn đề trích xuất
- Cyrillic: `21_2026_TT-BTС_697953.docx` có С (U+0421) thay C -> in cp1252 lỗi; so khớp ký hiệu cần NFKC + map Cyrillic->Latin (С А В Е Н К М О Р Т Х). Chỉ 1/108 tên file; nội dung thân chưa quét.
- Khoảng trắng: 107/108 có NBSP trong thân; dòng chỉ-khoảng-trắng, trailing space, dòng `-------`. Chuẩn hóa NFC, \xa0 -> space.
- Ảnh: chỉ 1 file (13_VBHN-BXD, 7 ảnh) - chưa xem nội dung ảnh.
- Bảng: strip tag làm mất cấu trúc ô; cần parse w:tbl/w:tr/w:tc (hàng -> "a | b | c"); loại bảng bố cục 2 ô.
- Một `<w:p>` = một dòng; tiêu đề Chương nằm 2 dòng; cần loại "Nơi nhận" và "./.".

## 8. Khuyến nghị
Chunking:
1. Parse cây: Document -> [Phần] -> [Chương] -> [Mục] -> Điều -> Khoản -> Điểm. Chunk = Điều; nếu > ~1.5-2k token tách theo Khoản (giữ tiêu đề Điều + "Khoản N" làm prefix); nhóm khoản/điểm ngắn liền kề.
2. Prefix ngữ cảnh mỗi chunk: `{loại} {số hiệu} - {trích yếu} > Chương > Mục > Điều N. Tiêu đề > khoản`.
3. Tách Phụ lục/bảng/biểu mẫu thành chunk riêng (`appendix`/`table`, bảng -> hàng kèm header cột), không dính vào Điều cuối.
4. TB/CĐ/CT/KH (không có Điều): chunk theo đoạn/đề mục số, 300-600 từ, overlap nhỏ.
5. QĐ kèm Quy định/Quy chế: văn bản con với id riêng (`{doc}#qd.dieu1` vs `{doc}#qc.dieu1`).
6. VBHN: bỏ `[n]` khỏi text embed, lưu `footnote_refs`, `amended_by`, `status` (added/amended/repealed) từ khối chú thích; tách khối chú thích cuối khỏi chunk Điều.
7. Loại Quốc hiệu, Nơi nhận, chữ ký khỏi embed (giữ người ký trong metadata).

Metadata: doc_id (id cuối tên file), source_filename (NFC, đã map Cyrillic), doc_type (NQ/NĐ/TT/QĐ/CT/CĐ/TB/KH/HD/VBHN), so_hieu chuẩn hóa, issuing_body, issuing_level (TW/Bộ/UBND), province, issue_date (ISO), effective_date, superseded_by, amends[], replaces[], repeals[], legal_basis[], is_consolidated + consolidated_from, trích yếu/lĩnh vực, hierarchy (chuong, muc, dieu, khoan, diem), chunk_type (body/appendix/table/footnote/preamble), parent_doc_id, char offsets, text_hash.

Versioning: dựng đồ thị quan hệ (sửa đổi/thay thế/bãi bỏ/hợp nhất/tiếp tục áp dụng) từ "Căn cứ", điều khoản hiệu lực và footnote VBHN; khi truy vấn ưu tiên VBHN hoặc bản mới nhất, lọc theo ngày hiệu lực.

Chưa kiểm tra: parse cây đầy đủ cho 108 file (độ liên tục số Điều), Cyrillic trong thân, nội dung bảng/ảnh.


---

# Bổ sung (đọc thêm 44 file)

## B0. Phương pháp và độ tin cậy
- Script: `C:\AI\LegalRAG\scripts\analysis\dump_docx.py` (zipfile + XML, đọc đúng thứ tự w:p / w:tbl; bảng -> dòng `[T] a | b | c`; python-docx vẫn không cài), `type_stats.py` (gộp theo loại). Output text/JSON ở `scripts\analysis\out_extra\` (44 file) và `out_all\` (108 file; tái tạo được, có thể xóa).
- ĐẾM/ĐO BẰNG SCRIPT (regex trên dòng đã trích): mọi con số trong bảng B2 và các số "n/108". Regex: `^Điều N[a-zđ]?\.`, `^Chương [IVXL]+`, `^Mục \d+`, `^[a-zđ]\) `, `^PHỤ LỤC|^Phụ lục`, `^\[\d+\]`. Là xấp xỉ: không phân biệt Điều thật với Điều trích dẫn / Điều nằm trong biểu mẫu.
- NHẬN XÉT TAY: với 44 file, tôi xem đầu (header, trích yếu, căn cứ), danh sách dòng tiêu đề cấu trúc, đoạn hiệu lực/thay thế và đuôi file; KHÔNG đọc toàn văn từng file (nhiều file 30-170k ký tự). Các kết luận "kiểu mẫu" dưới đây dựa trên phần xem này.
- Trung thực: báo cáo gốc không liệt kê tên 12 file đã đọc nên không thể loại trừ chắc chắn chồng lấn. Tôi tránh các file được nêu tên (13_VBHN-BXD, 11_2026_QD-UBND, 20_2026_QD-UBND, 1176_QD-BQP). 1784_QD-BKHCN và 1563_HD-UBTVQH15 có xuất hiện trong thống kê cũ nhưng nay được xem kỹ hơn. Con số đáng tin: 44 file mới (tổng đã xem là 44 + tối đa 12 nếu không chồng lấn).

## B1. Danh sách 44 file đọc thêm
- QĐ (17): 1314_QD-UBND, 1552_QD-UBND, 142_QD-QLD, 1709_QD-BKHCN, 1784_QD-BKHCN, 207_QD-BHXH, 331_QD-BXD, 367_QD-UBND, 382_QD-CHQ, 403_QD-BCT, 423_QD-BVHTTDL, 426_QD-TTg, 440_QD-BTC, 499_QD-BGDDT, 563_QD-BYT, 750_QD-BNNMT, 785_QD-VP
- VBHN (5): 12_VBHN-BXD, 28_VBHN-VPQH, 29_VBHN-VPQH, 48_VBHN-VPQH, 49_VBHN-VPQH
- NQ-CP (4): 33, 36, 42, 47
- TB (3): 108_TB-VPCP, 97_TB-VPCP, 654_TB-KHH
- TT (4): 12_2026_TT-BCT, 16_2026_TT-BTC, 19_2026_TT-BTC, 20_2026_TT-BTC
- NĐ (4): 69_2026, 72_2026, 74_2026, 76_2026 (ND-CP)
- CĐ (3): 20, 22, 23 (CD-TTg)
- KH (3): 1781_KH-SGDDT, 58_KH-UBND, 78_KH-UBND (hết 3/3)
- HD (1): 1563_HD-UBTVQH15 (hết 1/1)

Tỷ lệ đọc thêm: QĐ 17/60, VBHN 5/10, NQ 4/8, TB 3/7, TT 4/7, NĐ 4/7, CĐ 3/4, KH 3/3, HD 1/1; CT 0 (1 file, đã đọc vòng 1). Không đạt mục tiêu 54 (được 44).

## B2. Thống kê theo loại (script, toàn 108 file; "Điều" = dòng bắt đầu `Điều N.`)
| loại | n | có Điều | có Chương | có Phụ lục | có bảng dữ liệu* | Điều trùng số | số Điều giảm đột ngột | có chú thích `[n]` | median ký tự |
|---|---|---|---|---|---|---|---|---|---|
| QĐ | 60 | 60 | 8 | 27 | 36 | 8 | 8 | 9 | 17.861 |
| VBHN | 10 | 10 | 9 | 3 | 4 | 3 | 3 | 9 | 77.663 |
| NQ | 8 | 5 | 0 | 4 | 4 | 0 | 0 | 2 | 14.743 |
| TB | 7 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 10.166 |
| TT | 7 | 7 | 0 | 2 | 4 | 0 | 0 | 1 | 18.194 |
| NĐ | 7 | 7 | 4 | 3 | 3 | 0 | 0 | 0 | 50.966 |
| CĐ | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 8.414 |
| KH | 3 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 12.007 |
| CT | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 15.372 |
| HD | 1 | 1 | 0 | 1 | 1 | 0 | 0 | 0 | 28.996 |

*bảng dữ liệu = bảng >2 cột hoặc >3 hàng (heuristic; đã loại bảng bố cục header/chữ ký). `[n]` ở loại không phải VBHN là chú thích cuối trang dạng text, không phải chú thích sửa đổi.
Tổng corpus: 90 file có Điều (báo cáo cũ ghi ~85 -> sửa), 1162 Điều đầu dòng (khớp số cũ), 21 file có Chương, 8 file có Mục.

## B3. Mẫu cấu trúc mới / ngoại lệ (nhận xét tay trừ khi ghi "script")
1. NQ-CP không phải lúc nào cũng có Điều: 3/8 NQ (33, 36, 41; script) là nghị quyết "Phiên họp" (xây dựng pháp luật / thường kỳ), không có Điều; mở bằng "Căn cứ ... Trên cơ sở thảo luận ... QUYẾT NGHỊ:" rồi văn xuôi + `I. / 1. / a)`; có Phụ lục (36). 36_NQ-CP đánh số 1..26 liên tục xuyên các mục La Mã (khoản "24.", "25." sau mục III) nên không reset số theo mục. NQ-CP 42, 47 là NQ ngắn (2-4 Điều; 42 có Phụ lục danh mục). Sửa kết luận cũ "NQ 2026 ngắn (4 Điều + Phụ lục)": chỉ đúng với một phần.
2. QĐ có ba dạng: (a) QĐ có Điều trực tiếp + bảng phụ lục (331, 367, 1552, 142: 2-5 Điều); (b) QĐ + văn bản kèm (Quy chế/Quy định/Chương trình/Bộ quy tắc/Kế hoạch: 1314, 1784, 423_BVHTTDL, 1709, 207): Điều 1-3 của QĐ rồi Điều 1..N của văn bản kèm; (c) QĐ-TTg chức năng nhiệm vụ trình bày thẳng một văn bản (426_QD-TTg: tiêu đề "QUY ĐỊNH CHỨC NĂNG..." rồi Điều 1-7, không có lớp QĐ bọc) nên id Điều không đụng nhau. Điều trùng số: 8/60 QĐ (script).
3. QĐ công bố TTHC (403, 440, 750, 367, 1552, 785): thân 2-3 Điều rất ngắn, giá trị nằm ở Phụ lục: "PHẦN I. DANH MỤC", "PHẦN II. NỘI DUNG CỤ THỂ", bảng STT | Mã TTHC | Tên | Căn cứ; 440 có "Phụ lục 11 - Mẫu văn bản...". Dòng phụ lục viết nhiều kiểu: `PHỤ LỤC`, `Phụ lục`, `PHỤ LỤC I`, `PHỤ LỤC.`. Bảng có ô gộp: nhãn lặp 3 lần trong dòng (`THỦ TỤC...THỦ TỤC...THỦ TỤC...` ở 1552) -> cần khử lặp ô gộp.
4. QĐ chủ yếu là bảng số liệu: 563_QD-BYT (108k ký tự, 3 Điều + Phụ lục giá dịch vụ), 499_QD-BGDDT (27 bảng quyết toán, 3 Điều). Bảng chiếm phần lớn nội dung -> chunk bảng theo nhóm hàng, không embed theo Điều.
5. Hiệu lực không đồng bộ với ngày ký: 367_QD-UBND ký 09/03/2026 nhưng "có hiệu lực từ ngày 15/02/2026" (hồi tố); 403_QD-BCT ký 09/03 hiệu lực 10/04/2026; 69_2026_ND-CP hiệu lực 20/04/2026. Cần effective_date riêng, không suy từ issue_date.
6. Thay thế/bãi bỏ ghi ở Điều hiệu lực: "thay thế Quyết định số 3014/QĐ-TCHQ ..." (382), "thay thế Quyết định số 2477/QĐ-BKHCN ngày 26/9/2024" (1784; ngày dạng 26/9/2024). TT bãi bỏ (12_2026_TT-BCT, 16 và 19_TT-BTC): Điều 1 là danh sách văn bản bị bãi bỏ (`1. Thông tư số 89/2021/TT-BTC ngày ...`), Điều 2 hiệu lực, Điều 3 chuyển tiếp -> trích `repeals[]` bằng regex trực tiếp từ Điều 1, dễ hơn VBHN.
7. NĐ sửa đổi (69_2026, 76_2026): mỗi Điều là một thao tác ("Điều 1. Sửa đổi, bổ sung điểm i khoản 2 Điều 2 như sau:", "Bổ sung Điều 5a vào sau Điều 5"), nội dung mới nằm trong dấu “ ” và bắt đầu bằng số khoản/điểm gốc (`6.`, `i)`). Dòng `6.`/`i)` trong trích dẫn không phải khoản/điểm của văn bản này -> parser phải theo dõi trạng thái trong-ngoặc-kép hoặc dựa vào dòng "như sau:". 69 còn có tiêu đề phụ "1. Bổ sung khoản 6" xen giữa.
8. Chương/Mục hiếm ở QĐ/TT: Chương ở 8/60 QĐ, 0/7 TT, 4/7 NĐ (script). 74_2026_ND-CP: 3 Chương, 6 Mục, 33 Điều, Mẫu 01A/01B/02A..., 17 bảng, ~170k ký tự (file dài nhất). 1784_QD-BKHCN: Chương II chia Mục 1-4, nhưng Điều đánh số liên tục qua các Mục (Điều 10, 11... không reset); Điều 29 "Sửa đổi, bổ sung Quy chế" nằm cuối văn bản kèm.
9. Chữ "Chương trình" đầu dòng (vd 1784: "Chương trình công tác gồm..."): regex `^Chương` thuần nhận nhầm; dùng `^Chương [IVXL]+\s*$`.
10. VBHN - vị trí marker chú thích KHÔNG cố định (sửa mục 4): `Điều 83.[40] (được bãi bỏ)` (sau số Điều); `Điều 8. Phân loại ...[5]` (sau tiêu đề); `1.[2] Khiếu nại là...` (sau số khoản, trước nội dung); `a)[6] Trường hợp...` (sau điểm); `Quốc hội ban hành Luật Khiếu nại[1].` (trong lời ban hành). Khoản/Điều bị bãi bỏ còn lại dạng `8.[5] (được bãi bỏ)` (xác nhận "Điều rỗng"; 49_VBHN-VPQH: Điều 83 và 1 khoản). Chú thích có thể là thay cụm từ ("Cụm từ “các khoản 5, 6, 7 và 8” được thay thế bằng cụm từ “...” theo quy định tại điểm đ khoản 15 Điều ...") chứ không phải cả Điều. Một số chú thích dài trích nguyên văn điều luật khác ([1] 28_VBHN: "Luật Tiếp công dân số 42/2013/QH13 có căn cứ ban hành như sau:", [33]: "Điều 35 và Điều 36 của Luật Tiếp công dân ... quy định như sau:") -> khối chú thích chứa "Điều N" của văn bản khác, không được parse thành Điều của VBHN.
11. VBHN - phần đầu: dòng sau tên loại ("LUẬT / KHIẾU NẠI" hoặc "NGHỊ ĐỊNH / QUY ĐỊNH CHI TIẾT...") là câu "Luật Khiếu nại số 02/2011/QH13 ngày 11 tháng 11 năm 2011 của Quốc hội, có hiệu lực kể từ ngày 01 tháng 7 năm 2012, được sửa đổi, bổ sung bởi:" + danh sách đánh số 1..4 kèm hiệu lực từng văn bản (nguồn `amended_by`). "Căn cứ" và lời ban hành của VĂN BẢN GỐC (Căn cứ Hiến pháp 1992; Luật Tổ chức Chính phủ ngày 25/12/2001) vẫn được giữ -> legal_basis của VBHN là căn cứ của bản gốc, đã lỗi thời, không phải căn cứ hiện hành. Khác biệt: VBHN-BXD số "12/VBHN-BXD" nhưng loại là NGHỊ ĐỊNH; VBHN-VPQH loại là LUẬT -> doc_type lấy từ dòng sau Số, không chỉ từ ký hiệu `VBHN`.
12. VBHN - đuôi: có thể kèm biểu mẫu gốc chứa "Nơi nhận" + "THỦ TRƯỞNG CƠ QUAN, ĐƠN VỊ (Ký tên, đóng dấu)" (12_VBHN-BXD có 3 khối "Nơi nhận", 2 trong đó là mẫu biểu). Quy tắc cũ "cắt từ Nơi nhận" sẽ cắt nhầm; chỉ cắt khối chữ ký chính.
13. TB (0/7 có Điều; script): TB kết luận (97, 108_TB-VPCP) mở bằng "Ngày D tháng M năm 2026, tại ..." rồi `I. ĐÁNH GIÁ CHUNG / II. ... / 1. 2. / a) b)`; không có "Căn cứ"; kết "Văn phòng Chính phủ thông báo để ... thực hiện./." Tham chiếu số hiệu Đảng dạng `466-TB/VPTW` (khác kiểu `N/LOẠI-CQ`). 654_TB-KHH là thông báo hành chính (Thuế tỉnh), có "- Căn cứ Quyết định số ... ngày 18/8/2025" dạng gạch đầu dòng, các "Bước 1..." và URL.
14. CĐ: loại ghi "CÔNG ĐIỆN"; sau tên có "THỦ TƯỚNG CHÍNH PHỦ điện:" + danh sách nơi nhận điện trên một dòng (ngăn bằng `;`); thân `1. 2.` + `a)`; không có Căn cứ; 20_CD-TTg có chú thích `[1]..[5]` kiểu cuối trang (danh sách địa phương) - không phải VBHN.
15. KH (3/3 không Điều): `I./II./III.` + `1.`/`1.1.` (78 có tiểu mục `1.1.`); 78 và 1781 có "Căn cứ ...", 58 chỉ "Thực hiện Kế hoạch 25-KH/TU ...". Số hiệu Đảng `25-KH/TU`, `213-KL/TW`, `Chỉ thị số 23- CT/TW` (khoảng trắng chèn). 58_KH-UBND có mục "II." HAI lần (II. MỘT SỐ CHỈ TIÊU..., II. NHIỆM VỤ VÀ GIẢI PHÁP): lỗi đánh số gốc, không dựa vào tính liên tục số La Mã.
16. HD-UBTVQH15 (1563): hướng dẫn 1..9 + PHỤ LỤC gồm 9 "Mẫu số NN/UBTVQH" chứa điều khoản mẫu `Điều 1..5` bên trong. 6 dòng `Điều N.` đó KHÔNG phải Điều thật -> HD bị đếm "có Điều" (bảng B2) nhưng thực chất 0 Điều thật. Tương tự 74_ND-CP, 750_QD-BNNMT có "Mẫu số ..." chứa biểu mẫu.
17. Cyrillic trong THÂN (sửa mục 7; script quét 108 file): 3 file: `20_CD-TTg` ("Cổng TTĐTCР" - Р Cyrillic), `99_TB-VPCP` ("NN&MТ, ТР" - Т Cyrillic), `423_QD-TTg_697172` - đáng chú ý nhất vì `р)` và `с)` (Cyrillic) làm nhãn ĐIỂM -> regex `[a-zđ]\)` bỏ sót điểm. Cần NFKC + map Cyrillic->Latin trước khi parse. Cộng tên file `21_2026_TT-BTС`: 4/108 file bị ảnh hưởng.
18. Chú thích VBHN (script, sửa mục 4): `word/footnotes.xml` chỉ có ở 13_VBHN-BXD. Chú thích `[n]` dạng text: 10_BXD 57, 11_BXD 47, 12_BXD 11, 28_VPQH 33, 29_VPQH 19, 33_VPQH 123, 48_VPQH 14, 49_VPQH 41, 10_BYT 9 (13_BXD: 0 vì dùng footnotes.xml). Tức 9/10 dạng text (9-123), 1/10 footnotes.xml; mục 4 cũ ghi "7/10 có 9-57" là sai.

## B4. Chỗ kết luận cũ cần sửa
- Mục 3: "~85 file có Điều" -> 90/108 (script). NQ không luôn có Điều (3/8 không). HD-UBTVQH15 được đếm có Điều nhưng đó là điều mẫu trong phụ lục.
- Mục 4: VBHN chú thích 9/10 text + 1/10 footnotes.xml (tối đa 123); marker `[n]` có thể đứng sau số khoản/điểm/trong lời ban hành, không chỉ cuối tiêu đề; thân giữ luôn căn cứ của văn bản gốc.
- Mục 7: Cyrillic ở thân có thật (3 file, 1 file hỏng nhãn điểm); "Nơi nhận" xuất hiện nhiều lần trong một file.
- Mục 8, khuyến nghị 7: "loại Nơi nhận" -> chỉ loại khối Nơi nhận/chữ ký chính. Thêm: theo dõi trạng thái trong-ngoặc-kép cho NĐ/TT sửa đổi; khử lặp ô gộp bảng; chunk bảng lớn (563_QD-BYT, 499_QD-BGDDT) theo nhóm hàng; tách TTHC (mã TTHC) thành bản ghi riêng; doc_type VBHN lấy từ dòng sau Số.
- Mọi số lượng trong báo cáo vẫn là xấp xỉ regex; chưa kiểm tay độ chính xác của regex.

## B5. Chưa làm
- Chưa đọc toàn văn 44 file (chỉ cấu trúc/đầu/đuôi/đoạn hiệu lực); chưa đạt ~54 file (được 44).
- Chưa đối chiếu danh sách 12 file vòng 1 (báo cáo gốc không liệt kê) nên tổng "đã xem" không chính xác.
- Chưa xem ảnh trong 13_VBHN-BXD; chưa kiểm tra độ liên tục số Điều bằng parser cây đầy đủ; chưa kiểm tra độ chính xác `amended_by` tự trích.
