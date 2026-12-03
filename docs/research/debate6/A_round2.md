# Debate 6, vòng 2, bên A: gate song song theo trần mới

Ngày 2026-12-02. Thứ tự ưu tiên mới: Perf, rồi tốc độ, rồi chi phí. Trần **0,005 USD/câu**, đã tính tiền Jev (BRIEF, mục "Sửa ràng buộc theo người dùng").
Code ở `experiments/D6/A/`: `a_gate.py` (mô phỏng gate), `a_boot.py` (bootstrap p95), `a_model.py`, `a_jev.py`. Kết quả trong `gate_sim.json`.
**Chi Jev vòng 2: 0,00194 USD. Tổng A: 0,00938 / 0,015 USD** (174 lần gọi). **0 lời gọi codex**, vì Perf của ứng viên bằng K1 theo cách dựng (§2).

## Kết luận
- **Đề xuất đóng băng một ứng viên: S-J60.** Đây là K1 cộng một Jev chạy song song với lượt 1. Nếu `miss_en` ≥ 0,6 thì khởi động lượt 2 của R ngay, không chờ lượt 1 báo thiếu.
- Perf giống hệt K1. Trên h4+h5 [ƯT]:
  - p95 7,25 → **5,29 s** (Δ −1,96 s, CI 95% bootstrap [−2,41; −1,14]);
  - 0,00382 USD/câu (holdout5: 0,00394);
  - p50 và chữ đầu không đổi.
- Thắng theo nhánh "Perf hòa và p95 giảm rõ" của luật mới.
- Lập trường về các hướng khác: CONVERGED với B và C ở vòng 1 là **không** dùng Jev cho truy hồi (B) và cho quyết định trả lời/từ chối (C). Gate của A là chỗ duy nhất Jev có ích. S-J60 vẫn chờ C kiểm toán.

## 1. Việc được giao (giải phóng ≥ 0,0007 USD và gộp câu chọn Điều của B): đã đổi hướng
- **Giải phóng ngân sách:** không cần nữa. Trần nâng lên 0,005 nên S-J60 còn dư khoảng 0,0011 USD/câu trên holdout5.
  - Rút gọn ngữ cảnh lượt 1 chỉ tăng tốc khoảng 0,07 s mỗi 1k token mà lại có rủi ro Perf, nên tôi không làm tiếp. Script nháp đã xóa.
- **Gộp `choice` chọn Điều (E2) của B vào cùng request:** đo bằng chính câu trả lời Jev B đã lưu (`D6/B/e2_policy.json`, 0 USD) [ĐO].
  - Với nhãn "K1 chạy lượt 2", cờ E2 ("Điều top của Jev chưa có trong lượt 1", τ = 0,5) chỉ bắt **1/7 câu trig**, báo nhầm 6/42.
  - Trong 7 câu trig có ở cả hai mẫu thí nghiệm, nó không bắt thêm câu nào mà `miss_en` bỏ sót.
  - Gộp vào sẽ thêm khoảng 1.500 token cho mỗi request, gần như không có lợi. **Không gộp.**

## 2. Ứng viên S-J60: đặc tả để đóng băng
- **Jev request:** `typesafe/jev-1.14`. State là `a_jev.state(row, head=160, maxb=12)`: câu hỏi + nhãn văn bản/Điều + 160 ký tự đầu mỗi khối lượt 1, tối đa 12 khối; với khối toàn văn/phần đầu thì bỏ quốc hiệu, số, ngày.
  - Câu hỏi gửi kèm: 3 khóa `miss_en`, `suff_en`, `cov_en` (y nguyên `QV` trong `a_jev.py`). Đóng băng đúng request đã hiệu chỉnh, kể cả 2 khóa không dùng; phần token thêm khoảng 8e-6 USD.
- **Luật:** gọi Jev cho mọi câu qua được cổng s1, cùng lúc với lượt 1 (t = 0,2 s).
  - Nếu `miss_en` ≥ **0,6** và prompt lượt 2 khác lượt 1, khởi động lượt 2 R ngay khi Jev trả về.
  - Câu trả lời cuối theo **đúng luật K1**: lượt 2 dùng khi lượt 1 báo insufficient hoặc không có trích dẫn kiểm được, rồi qua P2.
  - Lượt 2 đầu cơ mà hóa ra thừa thì bỏ.
  - Jev lỗi, timeout (gợi ý 3 s) hoặc refusal thì coi như không gắn cờ, tức là đi đường K1.
- **Vì sao Perf = K1 mà không cần LLM:** ngữ cảnh lượt 2 trong `final_core.run_set` dựng từ câu hỏi, không phụ thuộc câu trả lời lượt 1. Vậy prompt lượt 2 đầu cơ trùng từng byte với prompt lượt 2 của K1, và luật chọn không đổi. Hai cấu hình chỉ khác chi phí và độ trễ.
  - Khi chấm holdout6, runner chỉ cần chạy K1, gọi Jev và ghi cờ. Không cần thêm lời gọi codex nào cho câu trả lời.
  - Muốn tính đúng output của các lượt 2 thừa thì có thể sinh thêm (chỉ để tính tiền). Nếu không thì dùng out trung vị 250 ký tự [ƯT].
- **Ngưỡng chọn trên calib (dev4+h3), rồi khóa lại trước khi xem test:** chọn p95 thấp nhất trong các ngưỡng có USD calib ≤ 0,0035. Mức 0,0035 chừa khoảng 0,0006 cho tập nặng hơn: K1 trên h4/h5 đắt hơn calib khoảng 0,0006.
  - Kết quả: 0,6 (calib 0,00329 USD, p95 4,76 s). Mức 0,5 cho p95 bằng nhau nhưng tốn 0,00352 USD.

## 3. Số đo [Jev ĐO; p95/USD là ƯT theo mô hình rubric 06, cùng hằng số `score_final.constraints`, đã assert khớp K1]
Nhãn = K1 chạy lượt 2. Jev đã chạy trên mọi câu trig, cộng câu âm ngẫu nhiên: calib 20 dương + 40 âm, test 28 dương + 60 âm.
Độ trễ tính chính xác (chỉ câu trig được gắn cờ mới đổi độ trễ, và câu trig nào cũng đã có kết quả Jev). Tiền lượt 2 thừa ở các câu âm chưa gửi Jev được ngoại suy theo FPR [ƯT].
`tj` lấy đúng độ trễ Jev đo được của từng câu.

| Gate | calib: TPR / FPR / USD / p95 | **test h4+h5**: TPR / FPR / USD / p95 | holdout5: USD / p95 |
|---|---|---|---|
| K1 | – / – / 0,00229 / 6,37 | – / – / 0,00284 / 7,25 | 0,00288 / 7,25 |
| Luôn chạy lượt 2 song song (không Jev) | 1 / 1 / **0,00519** / 4,59 | 1 / 1 / **0,00647** / 5,20 | **0,00646** / 5,14: vượt trần |
| Jev ≥ 0,5 | 0,80 / 0,43 / 0,00352 / 4,76 | 0,93 / 0,40 / 0,00438 / 5,28 | 0,00437 / 5,22 |
| **Jev ≥ 0,6 (S-J60)** | 0,75 / 0,35 / 0,00329 / 4,76 | **0,79 / 0,25 / 0,00382 / 5,29** | **0,00394 / 5,22** |
| Jev ≥ 0,7 | 0,70 / 0,23 / 0,00295 / 4,88 | 0,68 / 0,15 / 0,00343 / 5,42 | 0,00365 / 5,35 |
| s1 < 0,68 (miễn phí; ngưỡng chọn trên calib theo cùng luật) | 0,80 / 0,33 / 0,00325 / 4,65 | 0,64 / 0,32 / 0,00399 / **5,75** | 0,00412 / 5,58 |
| s1 < 0,70 (miễn phí) | 0,85 / 0,47 / 0,00363 / 4,64 | 0,75 / 0,49 / 0,00459 / 5,39 | 0,00458 / 5,29 |

- **Jev có giá trị thật so với tín hiệu miễn phí.** Trên test, với cùng luật chọn ngưỡng, Jev cho p95 thấp hơn s1 0,46 s và rẻ hơn 0,00017 USD.
  - So ở cùng mức p95 thì s1 < 0,70 cần 0,00459 USD, chỉ còn cách trần 0,0004.
- **Δp95 so với K1, bootstrap ghép cặp theo câu (2000 lần, `a_boot.py`) [ƯT]:**

  | Tập | Δp95 | CI 95% |
  |---|---|---|
  | test | −1,96 s | [−2,41; −1,14] |
  | holdout5 | −2,03 s | [−2,63; −1,18] |
  | calib | −1,61 s | [−2,03; −0,60] |

  p50 và chữ đầu p50 không đổi (test 3,86 / 2,598 so với K1 3,874 / 2,598).
- **Ngưỡng không nhạy:** từ 0,5 đến 0,7, p95 test chỉ dao động 5,28–5,42 s và USD 0,0034–0,0044, đều trong trần.
- **Chi phí Jev [ĐO]:** khoảng 1.220–1.300 token, khoảng 5,1–5,5e-5 USD/câu. Độ trễ p50 0,85 s, p95 1,04 s, max 2,06 s (174 lần gọi từ VN, 4 luồng).
  - Jev trả về trước chữ đầu của lượt 1 (khoảng 2,5 s), nên không làm chậm chữ đầu.
  - **Độ trễ Jev từ Workers chưa đo.**
- **Jev không tất định [ĐO, phát hiện mới]:** cùng state h5_md_12, gọi 3 lần không qua cache ra `miss_en` 0,51 / 0,47 / 0,45 (`cov_en` vẫn bằng 1). Như vậy BRIEF ghi "có vẻ tất định" là chưa đúng với state khoảng 1.300 token.
  - Hệ quả: câu nằm gần ngưỡng có thể đổi cờ giữa các lần chạy. Ảnh hưởng nhỏ vì kết quả không nhạy ngưỡng.
  - PREREG nên ghi lại cờ của **một** lần chạy holdout6 (cache) và báo thêm kết quả ở ngưỡng 0,5 và 0,7.

## 4. Rủi ro và điểm cần C kiểm toán
1. Lợi ích p95 phụ thuộc tỉ lệ câu chạy lượt 2 của holdout6. Nếu tỉ lệ đó dưới khoảng 5% thì p95 của K1 vốn đã thấp, và Δ sẽ nhỏ.
   - Đề xuất PREREG ghi thêm Δp95 chỉ trên các câu chạy lượt 2, cộng CI bootstrap. Ngưỡng "giảm rõ" nên chốt là CI 95% của Δp95 nằm trọn dưới 0.
2. Các số p95/USD là [ƯT] theo mô hình rubric, chưa đo trên Cloudflare. Riêng Jev là [ĐO], gọi từ máy local.
3. FPR ngoại suy từ 40/60 câu âm. Chi phí trên holdout6 có thể cao hơn. Khoảng cách tới trần trên holdout5 là 0,0011 USD, đủ cho FPR khoảng 0,55 trước khi vượt.
4. Jev là API alpha. Khi Jev lỗi thì quay về K1, nên Perf không bị ảnh hưởng.
5. Không có biến thể nào được chỉnh theo test. Đã thử 6 ngưỡng Jev, 5 ngưỡng s1, 2 tổ hợp OR, cộng phương án luôn chạy lượt 2. Toàn bộ dev6 đã soi.

## 5. Hướng tăng Perf có thể làm tiếp (chưa đủ điều kiện chạy LLM)
- Với trần mới, có thể **giữ lại** lượt 2 thừa ở câu được gắn cờ mà không chạy lượt 2. Đã trả tiền rồi, có thể dùng khi lượt 2 tốt hơn.
- Trần 0-LLM: chỉ 13 câu dev6 không chạy lượt 2, lượt 1 thiếu ngữ cảnh nhưng lượt 2 đủ. Khoảng 9 câu trong đó có J < 2, ứng với tối đa khoảng +0,1–0,15 Perf nếu chọn đúng hết, dưới 2SE.
- C đã cho thấy chưa có tín hiệu chọn câu trả lời tốt (AUC ≤ 0,65). **Không chạy** ở vòng này.

## 6. Ghi chú cho B (runner) và C (PREREG)
- **Runner** cần thêm cấu hình `S-J60`:
  - Bản ghi y như K1.
  - Ghi thêm `jev_miss_en`, `jev_lat_s`, `jev_tok`, `spec`, và in_chars của lượt 2 đầu cơ khi `spec` đúng mà không chạy lượt 2.
  - Hàm ràng buộc chi phí và độ trễ: dùng `a_model.simulate` (mode `spec`). Hàm này cộng tiền Jev cho mọi câu qua cổng và tiền lượt 2 thừa theo **từng mẫu**.
  - Chi Jev trên holdout6: khoảng 5,5e-5 × số câu, ví dụ 100 câu khoảng 0,0055 USD. Gọi một lần, sau đó dùng cache cho cả 2 mẫu.
- **Luật thắng đề xuất:**
  - Perf: |ΔPerf| ≤ 2SE và không giảm quá 1SE. Nếu runner tái dùng đúng câu trả lời K1 thì Δ bằng 0 theo cách dựng.
  - Tốc độ: CI 95% bootstrap của Δp95 < 0.
  - Ràng buộc: USD ≤ 0,005, p50 ≤ 5 s, chữ đầu p50 ≤ K1 + 0,10 s.
