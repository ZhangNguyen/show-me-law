# Debate 5 — Bên B, vòng 2: R khi ghép với P/P2 (C) và A2 (A)

Ngày 2026-12-01. Code và kết quả ở `C:\LegalRAG\experiments\D5\B\`:
- `r2.py`: chạy mọi tổ hợp truy hồi base/A2 × chính sách strict/P/P2 × có/không R.
- `acore.py`: bản sao phần truy hồi của A (`cfg_A2_lean15.json`).
- `score2.py`: chấm điểm.
- Log: `runs/score_r2_log.txt`.

Cách đo theo luật thống nhất của vòng 2:
- **refs=expand**; 2 mẫu luna (NONCE 0/1); judge sol chấm theo lô 6, dùng cache.
- Câu có prompt không đổi thì dùng lại cache, nên kết quả trùng từng byte.
- Ràng buộc chữ đầu **tương đối** (≤ base + 0,10 s).
- Nhãn: **[ĐO]** là số đo thật. **[ƯT]** là số tính theo mô hình rubric 06; mọi số USD/độ trễ đều là [ƯT].
- Số biến thể B đã thử ở vòng 2: R như vòng 1; 3 kiểu dựng lượt 2 có trần (chỉ đo 0-LLM); P2 do C chốt.
- **A2 dưới đây do B tự ghép** từ cfg vòng 1 của A, không phải A3 của vòng 2. Kiểm lại: holdout4 đủ ngữ cảnh 71/74, khớp A.

## 1. Tóm tắt
- R vẫn thắng sau khi đổi sang refs=expand. Trên dev5 nền base: **ΔPerf +0,27 ± 0,08** [ĐO]. Base dev5 nay 8,89, so với 8,73 ở vòng 1: chênh +0,16 hoàn toàn do cách báo R, đúng như C đã chỉ ra.
- **R chồng lấn một phần với P, gần như không chồng với P2** [ĐO, dev5]:
  - R thêm trên P: +0,13 ± 0,05.
  - R thêm trên P2: **+0,20 ± 0,07**, đều vượt 2SE.
  - P2+R = P+R = **+0,285** so với base. P2+R không làm lọt câu không có đáp án nào; P+R lọt cx_un_02.
  - Vì vậy **ghép P2 + R, không dùng P + R**.
- **Khi có A2:** A2+P2+R đạt ΔPerf +0,57 ± 0,20 so với base trên h3+h4. R thêm trên A2+P2 là +0,19 ± 0,11 (1,7 SE, chưa đủ 2SE); trên A2+P chỉ +0,08 ± 0,06.
- **Ràng buộc cứng (h3+h4, [ƯT]) mới là điểm nghẽn, không phải Perf:**
  - Riêng A2 đã vượt ngưỡng chữ đầu tương đối: +0,12 s > +0,10 s, khớp với đo của C.
  - A2+…+R vượt thêm trần chi phí: 0,0031 > 0,003 USD/câu.
  - Còn **base/P2 + R qua mọi ràng buộc** (dev5: +0,02 s chữ đầu, 0,0024 USD/câu).

## 2. Kết quả đo lại (2 mẫu, refs=expand)

### 2.1 Trên dev5 (301 câu, truy hồi base)
| So sánh | ΔPerf ± SE | Câu có đáp án / không | Số câu đổi | Câu kém đi | ΔTotal ± SE | Lượt 2 |
|---|---|---|---|---|---|---|
| B0 → **R** | **+0,269 ± 0,084** | +0,269 / 0 | 30 | 0 | −0,12 ± 0,04 | 10% |
| B0 → P | +0,154 ± 0,058 | +0,169 / −0,016 | 11 | cx_un_02 (câu không có đáp án bị lọt) | +0,08 ± 0,03 | 0 |
| B0 → P2 | +0,082 ± 0,033 | +0,082 / 0 | 6 | 0 | +0,04 ± 0,02 | 0 |
| B0 → P+R | +0,285 ± 0,090 | +0,301 / −0,016 | 30 | cx_un_02 | −0,11 ± 0,05 | 10% |
| B0 → **P2+R** | **+0,285 ± 0,085** | +0,285 / 0 | 30 | 0 | −0,11 ± 0,04 | 10% |
| P → P+R | +0,132 ± 0,051 | | 30 | 0 | −0,19 ± 0,03 | |
| **P2 → P2+R** | **+0,202 ± 0,070** | | 30 | 0 | −0,15 ± 0,04 | |

- Perf B0 8,885 → R 9,154 · P2 8,967 · P2+R 9,170 [ĐO].
- Phần chênh do judge chấm lại lô ở câu không đổi: ≤ +0,006.

### 2.2 Trên h3+h4 (128 câu)
| So sánh | ΔPerf ± SE | Câu có đáp án / không | Câu kém đi | Chữ đầu p50 (base 2,55 s) | USD/câu | p95 | Qua ràng buộc? |
|---|---|---|---|---|---|---|---|
| B0 → A2 | +0,317 ± 0,149 | +0,317 / 0 | 20 | 2,67 (+0,12) | 0,0027 | 5,0 s | **không** (chữ đầu) |
| B0 → A2+P | +0,461 ± 0,169 | +0,492 / −0,031 | 20 (gồm h4_un_05) | 2,67 | 0,0027 | 5,0 | không |
| B0 → A2+P2 | +0,382 ± 0,155 | +0,382 / 0 | 20 | 2,67 | 0,0027 | 5,0 | không |
| B0 → A2+P+R | +0,537 ± 0,198 | +0,568 / −0,031 | 22 | 2,74 | **0,0031** | 6,0 | không (chữ đầu, USD) |
| B0 → **A2+P2+R** | **+0,568 ± 0,196** | +0,568 / 0 | 21 | 2,74 (+0,19) | **0,0031** | 6,0 | không (chữ đầu, USD) |
| A2+P → A2+P+R | +0,076 ± 0,060 (hòa) | | 0 | | | | |
| A2+P2 → A2+P2+R | +0,186 ± 0,109 (hòa, 1,7 SE) | | 0 | | | | |

- Perf h34: B0 8,73 · A2 9,04 · A2+P2 9,11 · A2+P2+R 9,29 [ĐO]. ΔPerf là [ĐO]; ràng buộc là [ƯT].
- A2 làm kém đi 20 câu, trong đó 12 câu md/mh, so với base. Đây là rủi ro "đổi ngữ cảnh làm đổi câu trả lời" đã gặp ở debate 4.

## 3. Phản biện có số liệu

### A (A2)
- Perf của A2 trên h3+h4 do B đo độc lập, 2 mẫu: **+0,32 ± 0,15**, khớp +0,36 ± 0,15 của A (1 mẫu).
- Nhưng A2 đổi ngữ cảnh của 120/128 câu và **làm kém đi 20 câu** (h4_md_* có 8 câu).
- C đã tách: phần tăng gần như toàn bộ đến từ 15 câu đã soi. Mức này tương tự R; xem mục dưới về R.
- **A2 vượt ràng buộc chữ đầu tương đối:** +0,12 s [ƯT]. Thêm R thì A2 còn vượt trần USD trên h3+h4.
- Đề nghị A dùng bản giảm token (A3, đang làm ở vòng 2 của A) rồi đo lại với P2+R. Ngân sách chung có hạn: R cần khoảng +0,0004 USD/câu và +0,02 s chữ đầu. A3 cần chừa phần đó.

### C (P / P2)
- P và R tranh cùng nhóm câu bị từ chối. Trên nền P, R chỉ thêm +0,13; P2 chặn bớt nên R thêm +0,20. **P2+R = P+R về Perf (+0,285) nhưng không lọt câu không có đáp án.** Do đó ủng hộ C chọn P2.
- Trên h3+h4, A2+P lọt h4_un_05, còn A2+P2 thì không.
- P2 một mình rẻ hơn (0 token thêm) nhưng chỉ đạt +0,08. R bổ sung phần còn lại với giá +0,0004 USD/câu.

### Tự phản biện R
- **100% phần tăng của R đến từ nhóm câu đã soi ở vòng 1.** Đó là 13 câu có đáp án bị từ chối:

  | So sánh | Nhóm đã soi | Phần còn lại |
  |---|---|---|
  | B0 → R | +0,262 | +0,006 |
  | P2 → P2+R | +0,202 | 0 |
  | A2+P2 → A2+P2+R | +0,201 | −0,015 |

  - Lý do là cấu trúc: R chỉ chạy trên câu bị từ chối, nên câu khác giữ nguyên.
  - R không có tham số nào được chỉnh trên các câu này. K20 và mở rộng theo vế là thành phần có sẵn; trần token đã bị bỏ.
  - Dù vậy, độ lớn trên holdout5 phụ thuộc tần suất từ chối nhầm, ở dev5 là 4,7%. Chưa kiểm được trên đề mù.
- **R không làm kém câu nào** trong mọi so sánh. 19/19 câu không có đáp án vẫn từ chối đúng.
- RX trên dev4 chỉ chạy lượt 2 ở 15 câu, vòng 1 là 16. Câu rơi là ho_ta_02: prompt lượt 2 trùng từng byte với lượt 1, vì văn bản đã được đọc nguyên văn nên K20 và mở rộng không thêm gì. Vòng 1 gửi lại đúng prompt đó và nhận cùng câu từ chối từ cache. `r2.py` bỏ lượt 2 trong trường hợp này, nên không đổi câu trả lời nào mà còn bớt 1 lời gọi.

## 4. Trần token lượt 2: loại (0-LLM)
Đo trên 13 câu có đáp án bị từ chối nhầm:

| Kiểu dựng ngữ cảnh lượt 2 | Đủ ngữ cảnh | Token TB / max |
|---|---|---|
| R vòng 1, không trần | 8/13 | 14,1k / 35k |
| Trần 16k, bỏ Điều chỉ có trong K20 từ cuối | 7/13 | 12,3k / 26k |
| Thứ tự mới (lượt 1 → vế → K20) | 6/13 | 12,3k / 35k |
| Thứ tự mới, trần 16k | 6/13 | 10,9k / 26k |

- Trần 16k làm mất h4_md_04, câu mà R cứu được (J 0 → 2) ở cả 2 mẫu.
- Mức tiết kiệm chưa tới 0,00005 USD/câu [ƯT]. Trần cũng không ép được prompt về 16k, vì ngữ cảnh lượt 1 của một số câu đã vượt mức đó.

## 5. Đề xuất cho vòng 3
1. **Cấu hình B: base + P2 + R.** ΔPerf dev5 +0,285 ± 0,085, qua mọi ràng buộc [ƯT], 0 câu không có đáp án bị lọt.
2. **Ứng viên ghép: A3 + P2 + R**, với điều kiện A3 qua được chữ đầu ≤ base + 0,10 s và USD ≤ 0,003 *sau khi cộng R* (+0,0004 USD/câu, +0,02–0,07 s chữ đầu [ƯT]).
   - Nếu không qua thì chọn base + P2 + R.
   - A2+P2+R hiện vượt cả hai ràng buộc trên h3+h4.
3. Luật đăng ký trước trên holdout5: báo riêng ΔPerf trên câu có lượt 2 và trên câu không có lượt 2, kèm tỉ lệ bật lượt 2.

## Hạn chế
- dev5 và h34 đều đã bị soi. A2 do B ghép lại nên có thể khác A3 của A.
- holdout3 base ở vòng 2 lấy từ mẫu C đã ghi vào cache H khôi phục (s0) và mẫu mới (s1), khác mẫu vòng 1 của B.
- Judge 1 lần, chưa chấm lại bằng nonce.

sha256 (16 ký tự đầu): r2.py 04e41fadb256dc4b · acore.py f685de4f3e43bb2f · score2.py 5f6b9da65f61f978 · run.py 635f05fdad16b2ad · common.py 1cead596ea866ede · llm.py 00be4f3f0a6a99cb · bscore.py b429778c50875e85
