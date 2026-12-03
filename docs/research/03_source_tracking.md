# 03 - Theo dõi văn bản pháp luật mới: nguồn và kiến trúc

Ngày khảo sát: 2026-11-26. Chỉ vài request nhẹ, không scrape hàng loạt. Mục "chưa xác minh" là việc cần kiểm tra thủ công trước khi code.

## 1. thuvienphapluat.vn (TVPL)

Đã xác minh:
- robots.txt (https://thuvienphapluat.vn/robots.txt): `Allow: /` cho mọi bot, không Disallow, không crawl-delay. Khai báo `sitemap.xml` và `resitemap.xml`.
- Trang "Văn bản mới" (https://thuvienphapluat.vn/van-ban-moi), `/sitemap.xml` và trang thỏa ước đều trả HTTP 403 cho client tự động (UA generic). Có anti-bot/WAF chặn UA không phải trình duyệt, nên không lấy được bằng HTTP đơn giản.
- Có dịch vụ "Thông báo văn bản mới" qua email (https://thuvienphapluat.vn/chinh-sach-phap-luat-moi/vn/thong-bao-van-ban-moi/email?a=97). Trang tin tức có mục RSS theo chuyên mục tin (https://thuvienphapluat.vn/tintuc). Đó là RSS tin; chưa thấy RSS cho văn bản.
- Thỏa ước dịch vụ (https://thuvienphapluat.vn/page/viewcontentleft.aspx?key=20), theo tóm tắt tìm kiếm: dùng lại thông tin phi thương mại phải ghi nguồn "Theo www.ThuVienPhapLuat.vn"; tài khoản không được chia sẻ/bán lại. Không đọc được nguyên văn nên chưa biết có cấm crawl hay không.

Chưa xác minh: nguyên văn điều khoản bản quyền/crawl; tải docx/pdf có cần đăng nhập hoặc trả phí (hiểu biết chung: tải file gốc cần tài khoản/VIP, cần kiểm tra); có API chính thức hay không (không thấy).

Pháp lý (hiểu biết chung, không phải tư vấn pháp lý): văn bản QPPL là văn bản nhà nước, không thuộc đối tượng bảo hộ quyền tác giả (Luật SHTT, Điều 15). Phần TVPL tự biên soạn (tóm tắt, lược đồ, chú thích, văn bản hợp nhất, bản dịch, tin bài) và cơ sở dữ liệu tổng hợp có thể được bảo hộ. Crawl trái điều khoản hoặc vượt anti-bot có rủi ro hợp đồng và kỹ thuật.

Kết luận: về kỹ thuật không ổn định (403), về pháp lý rủi ro. Không dùng TVPL làm nguồn chính. Chỉ cân nhắc nếu xin được thỏa thuận/API thương mại.

## 2. Nguồn chính thống thay thế

### Công báo điện tử, congbao.chinhphu.vn (ưu tiên số 1)
- Có RSS (đã xác minh tại https://congbao.chinhphu.vn/rss.htm):
  - Văn bản mới đăng: https://congbao.chinhphu.vn/cac-van-ban-moi-ban-hanh.rss
  - Số Công báo mới: https://congbao.chinhphu.vn/cac-so-cong-bao-moi-dang.rss
- Trang chủ liệt kê số mới (vd Công báo số 588 ngày 26/11/2026) và có nút tải PDF cả số (CDN g7.cdnchinhphu.vn). Trang văn bản riêng có dạng `/van-ban/<loai>-so-<so>-<nam>-<co-quan>-<id>.htm`, `<id>` số làm khóa duy nhất.
- Chưa xác minh: robots.txt/điều khoản của congbao; có PDF/docx theo từng văn bản hay chỉ HTML (HTML đủ để ingest); độ trễ so với ngày ký (Công báo đăng sau vài ngày, đây là hạn chế).

### vbpl.vn, CSDL quốc gia về pháp luật (Bộ Tư pháp)
- Phiên bản mới vận hành chính thức từ 23/4/2026 (https://moj.gov.vn/portal/tin-tuc/chi-tiet/khai-truong-co-so-du-lieu-quoc-gia-ve-phap-luat-phien-ban-moi-tdxgbsd58c.html).
- robots.txt: cho phép chung, chặn `/api/` và `/Pages/`; có `https://vbpl.vn/sitemap.xml`. Không gọi API nội bộ của web; tôn trọng điều đó.
- Trang tra cứu https://vbpl.vn/van-ban/trung-uong có lọc loại, cơ quan, ngày ban hành, tình trạng hiệu lực, sắp xếp mới nhất, nút Xuất Excel. Danh sách render bằng JS nên fetch tĩnh không thấy kết quả. Có tình trạng hiệu lực và văn bản hợp nhất, hợp để đánh dấu sửa đổi/thay thế.
- Có tài liệu đặc tả API chia sẻ dữ liệu (ws.vbpl.vn, "lấy danh sách văn bản QPPL"), theo Nghị định 52/2015/NĐ-CP; tài liệu cũ, chưa chắc còn cho bản mới. Đường chính thống: đăng ký kết nối/xin API hoặc dump từ Cục CNTT Bộ Tư pháp.
- Chưa xác minh: RSS, định dạng tải file, điều khoản sử dụng.

### Khác
- chinhphu.vn (mục văn bản) và cổng các bộ: có thể có RSS riêng; chưa kiểm tra. Dùng bổ sung theo lĩnh vực.
- Dataset mở: không tìm thấy dataset văn bản pháp luật VN cập nhật chính thức. Dataset cộng đồng (nếu có) cũ, giấy phép không rõ; chỉ dùng bootstrap/eval.

## 3. Đề xuất kiến trúc

Nguồn: Công báo RSS (chính) + vbpl.vn (đối chiếu hiệu lực/hợp nhất, qua API chính thức nếu xin được). Không dùng TVPL.

1. Poll: Cloudflare Cron Trigger (Worker) mỗi 1-2 giờ giờ hành chính, 1 lần/ngày ngoài giờ. Chỉ fetch 1 RSS, UA ghi rõ tên bot + email liên hệ dự án, dùng `If-None-Match`/`If-Modified-Since`.
2. Phát hiện mới: khóa = số hiệu chuẩn hóa (vd `413/2026/NĐ-CP`) + id nguồn. Bảng D1 `source_docs(so_hieu, source, source_id, url, title, loai, co_quan, ngay_ban_hanh, status, content_hash, first_seen)`. Item RSS chưa có trong D1 thì tạo job. Dedup theo số hiệu giữa các nguồn, giữ mọi URL làm provenance. `content_hash` để bắt đính chính.
3. Hàng đợi: Cloudflare Queues, 1 message = 1 văn bản; retry backoff, DLQ; đồng thời 1-2, delay 2-5 giây giữa request tới nguồn.
4. Tải + parse: consumer gọi Container (backend Python) với URL. Ưu tiên HTML trang văn bản; chỉ có PDF thì parse text, PDF scan thì dùng `scripts/ocr_to_txt.py`. Lưu bản gốc vào R2.
5. Ingest tăng dần: dùng pipeline sẵn có (`src/rag/ingestion.py`, `chunking_legal.py`, `legal_versioning.py`, `document_header.py`) cho một văn bản, upsert Qdrant theo `doc_id=so_hieu`; BM25 cập nhật delta hoặc rebuild theo lô cuối ngày. Idempotent: cùng `content_hash` thì bỏ qua.
6. Quan hệ hiệu lực: trích từ nội dung ("sửa đổi, bổ sung", "thay thế", "bãi bỏ", "hết hiệu lực") bằng regex + đối chiếu trạng thái hiệu lực của vbpl.vn. Lưu cạnh `amends/replaces/repeals` giữa số hiệu. Văn bản bị thay thế gắn `status=het_hieu_luc`, `superseded_by`, KHÔNG xóa khỏi index (cần cho câu hỏi lịch sử); retrieval lọc/giảm hạng theo `status`, `citation_validator` cảnh báo khi trích văn bản hết hiệu lực. Sửa đổi một phần: gắn `amended_by` cấp văn bản và hiện cảnh báo.
7. Thông báo: bảng `subscriptions(user_id, loai[], co_quan[], linh_vuc[], kenh)`. Sau ingest, fan-out khớp metadata (lĩnh vực suy ra từ tiêu đề bằng phân loại/LLM, tái dùng `auto_filter.py`). Kênh theo thứ tự làm: in-app (bảng `notifications` + badge), email, rồi Web Push (VAPID). Mặc định digest hàng ngày để tránh spam; tức thì cho đăng ký "khẩn".
8. Quan sát: log mỗi lần poll (số item mới, lỗi); cảnh báo khi RSS trống/lỗi liên tiếp hoặc cấu trúc đổi.

Lưu ý nền tảng: Worker chỉ poll và đẩy queue; việc nặng ở Container (cold start chấp nhận được).

## 4. Rủi ro và giảm thiểu

| Rủi ro | Giảm thiểu |
|---|---|
| ToS/bản quyền TVPL | Không dùng TVPL; không lưu phần biên tập của họ; xin thỏa thuận nếu cần. Ghi nguồn gốc (Công báo/vbpl) trên citation. |
| Bị chặn/giới hạn (TVPL đã 403) | Nguồn chính thống, request thưa, cache có điều kiện, UA minh bạch, tôn trọng robots.txt (vbpl chặn `/api/`, `/Pages/`), không vượt bảo vệ. |
| Đổi HTML/RSS | Parser có test với fixture, cảnh báo khi 0 item/thiếu trường, giữ HTML thô ở R2 để re-parse, nhiều nguồn dự phòng. |
| Công báo trễ | Chấp nhận hoặc bổ sung cổng chinhphu.vn/bộ ngành; lưu cả `ngay_ban_hanh` và `ngay_dang_cong_bao`. |
| Sai quan hệ sửa đổi/thay thế | Đối chiếu 2 nguồn, gắn độ tin cậy, cảnh báo "có thể đã hết hiệu lực, kiểm tra tại vbpl.vn". |
| Trùng/đính chính | Khóa số hiệu + content_hash, giữ lịch sử phiên bản. |
| Spam thông báo | Digest, gộp theo lĩnh vực, giới hạn tần suất. |

## Khuyến nghị
1. Làm ngay: poller RSS Công báo (`cac-van-ban-moi-ban-hanh.rss`) + D1 + Queue + ingest tăng dần + thông báo in-app.
2. Song song: xin API/dump vbpl.vn từ Cục CNTT Bộ Tư pháp; kiểm tra robots.txt và điều khoản congbao.chinhphu.vn.
3. Bỏ TVPL khỏi pipeline tự động.

## Nguồn
- https://thuvienphapluat.vn/robots.txt
- https://thuvienphapluat.vn/page/viewcontentleft.aspx?key=20
- https://thuvienphapluat.vn/tintuc
- https://thuvienphapluat.vn/chinh-sach-phap-luat-moi/vn/thong-bao-van-ban-moi/email?a=97
- https://vbpl.vn/robots.txt
- https://vbpl.vn/van-ban/trung-uong
- https://vbpl.vn/gioi-thieu
- https://moj.gov.vn/portal/tin-tuc/chi-tiet/khai-truong-co-so-du-lieu-quoc-gia-ve-phap-luat-phien-ban-moi-tdxgbsd58c.html
- https://www.moj.gov.vn/qt/tintuc/Lists/ChiDaoDieuHanh/Attachments/1931/PL 01 Phuong an trich xuat va mo ta API CSDLQG.doc
- https://congbao.chinhphu.vn/ , https://congbao.chinhphu.vn/rss.htm
- https://congbao.chinhphu.vn/cac-van-ban-moi-ban-hanh.rss
- https://congbao.chinhphu.vn/cac-so-cong-bao-moi-dang.rss
