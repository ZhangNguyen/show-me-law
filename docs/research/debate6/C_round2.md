# Debate 6, bên C, vòng 2: phần mất ở câu đủ ngữ cảnh, kiểm toán A/B, đăng ký trước

Ngày 2026-12-02. Vòng 2 dùng trần mới của người dùng: **0,005 USD/câu**, thứ tự ưu tiên Perf → tốc độ → chi phí.

**Chi phí vòng 2:** 0 lời gọi Jev, 0 lời gọi codex. Tổng chi Jev của C vẫn là **0,005513 USD [ĐO]**.

Code ở `experiments/D6/C/`:
- `c_r2_diag.py` → `runs/r2_diag.json`;
- `c_audit_S.py` → `runs/audit_S.json`.

Toàn bộ dev6 đều **đã soi**.

## 1. Phần mất 0,56 ở câu đủ ngữ cảnh lượt 1 (0-LLM) [ĐO]
Tôi dùng nhãn `suff1` trong `diag_dev6.json` của B: 326/369 câu có đáp án. Perf mất được tính so với mức tối đa 9,25/câu, lấy trung bình 2 mẫu, rồi chia cho số câu có đáp án.

| Thành phần mất | dev6 | holdout5 |
|---|---|---|
| J (judge) | **0,285** | **0,485** |
| B (trích đúng Khoản) | 0,149 | 0,152 |
| A (trích đúng văn bản + Điều) | 0,095 | 0,068 |
| R (recall@10) | 0,031 | 0,043 |
| U (từ chối nhầm) | 0,002 | 0,004 |
| **Tổng** | **0,562** (khớp số 0,56 của B) | 0,753 |

- **Câu J yếu** (J trung bình < 2): 73/326. Chia theo nhóm: multi_doc 20/46, paraphrase 19/59, multi_hop 13/51, validity_reasoning 10/38, single 6/33.
- **Phần B mất ở Khoản.** Xét 860 lượt (Điều, Khoản) vàng:
  - 726 lượt trích đúng;
  - 95 lượt trích đúng Điều nhưng **sai Khoản** (LLM chọn quote ở Khoản khác);
  - 16 lượt có Khoản rỗng;
  - 23 lượt không trích Điều đó.
  - → Phần lớn lỗi nằm ở nội dung câu trả lời. Không có lỗi tất định nào để vá rẻ.
- **Giả thuyết "Jev sắp lại thứ tự khối" không có cơ sở 0-LLM.** Vị trí khối vàng trong prompt **không dự báo được** câu J yếu:

| AUC dự báo J yếu | vị trí khối vàng đầu tiên | vị trí khối vàng cuối | số ký tự đứng trước khối vàng | tổng ký tự ngữ cảnh |
|---|---|---|---|---|
| cal dev4+h3 (185 câu, 24 câu yếu) | 0,486 | 0,605 | 0,628 | 0,411 |
| chk h4+h5 (141 câu, 49 câu yếu) | 0,518 | 0,550 | 0,620 | 0,514 |

- Thêm hai số so sánh câu yếu với câu tốt:
  - khối vàng ở vị trí 0: 15% so với 20%;
  - trung vị vị trí khối vàng cuối: 3 so với 3.
- **Kết luận:**
  - **Không gọi Jev `choice` để sắp lại khối, và không chạy LLM.** Kể cả khi Jev đưa đúng Điều lên đầu, không có bằng chứng thứ tự khối ảnh hưởng đến J.
  - Tín hiệu duy nhất ổn định qua hai bộ là "số ký tự đứng trước khối vàng", AUC 0,62. Mức này yếu, dưới mốc 0,68–0,70.
- **Trần mới 0,005 USD với phần mất 0,56:**
  - Model sinh mạnh hơn hiện **không đo công bằng được**. Model sinh mạnh duy nhất có sẵn là sol, nhưng sol cũng là judge, nên sẽ bị thiên vị tự chấm. Ngoài ra chưa có giá và độ trễ chữ đầu cho model mạnh trong mô hình rubric, trong khi chữ đầu chỉ được tăng tối đa +0,10 s, và model mạnh thường chậm hơn ở chữ đầu.
  - Thêm token ngữ cảnh vô ích, vì nhóm câu này **đã đủ ngữ cảnh**.
  - Thêm token đầu ra đã thử ở D5 (prompt v4/v5, trả lời đủ từng vế): −0,14 / −0,05, và còn lọt 4/6 câu không có đáp án.
  - Tôi ghi đây là **việc cho debate sau**: thử model sinh mạnh qua OpenRouter, dùng judge khác model sinh, đo chữ đầu thật.

## 2. Kiểm toán vòng 1 của A và B

### 2a. Thiết kế S của A (gate Jev `miss_en` song song, chạy lượt 2 sớm), xét lại với trần 0,005
Tôi tính lại độc lập bằng `a_model.simulate` của A, ở chế độ chỉ đọc. Đầu vào là `jev_out_test.json` của A, không gọi Jev mới, và tj = 0,85 s (p50 đo được).

**Điểm phương pháp đã kiểm:**
- Mọi câu h4+h5 có chạy lượt 2 trong K1 đều có điểm Jev (assert). Một FP chỉ làm đổi chi phí, không đổi độ trễ, nên **p50, p95 và chữ đầu trên h4+h5 là chính xác** theo mô hình. Chỉ phần chi phí của FP phải ngoại suy, từ 60 câu âm ngẫu nhiên.

| Tập | τ | câu chạy lượt 2 / câu bị gắn cờ đúng | FPR (âm test) | p95 K1 → S [ƯT] | Δp95, CI95 (bootstrap ghép cặp, trên wall trung bình 2 mẫu) | USD/câu S [ƯT] |
|---|---|---|---|---|---|---|
| h4+h5 | 0,5 | 28 / 26 | 0,40 | 7,25 → 5,27 | −1,85 [−2,37; −1,12] | 0,00438 |
| h4+h5 | **0,7** | 28 / 19 | 0,15 | 7,25 → **5,43** | −1,44 [−2,28; −0,49] | **0,00343** |
| h4+h5 | 0,8 | 28 / 16 | 0,08 | 7,25 → 6,08 | −1,24 [−2,16; −0,25] | 0,00320 |
| h4+h5 | 0,9 | 28 / 12 | 0,05 | 7,25 → 6,65 | −0,88 [−1,92; −0,04] | 0,00306 |
| holdout5 | 0,7 | 18 / 13 | 0,21 | 7,25 → 5,35 | −1,46 [−2,56; −0,48] | 0,00365 |
| holdout4 | 0,7 | 10 / 6 | 0,09 | 7,05 → 5,58 | −1,01 [−2,26; 0,00] | 0,00324 |

- p50 và chữ đầu p50 **không đổi** (3,86 s và 2,60 s): Jev trả về trước chữ đầu của lượt 1.
- **Tái tạo số của A:** p95 5,43 so với 5,50 của A (A dùng tj = 1,0 s), USD 0,00343 so với 0,00348. Khớp.
- **Perf của S giống hệt K1 theo cấu trúc: đã kiểm bằng thực nghiệm [ĐO, 0-LLM, `c_check_spec.py`].**
  - Tôi dựng prompt lượt 2 **chỉ từ câu hỏi**, như lúc chưa có câu trả lời lượt 1, theo thứ tự khác với `run_set`.
  - Prompt dựng ra trùng từng byte với prompt lượt 2 mà K1 đã dùng ở **90/90 lượt chạy lượt 2 trên dev6** (cả 2 nonce).
  - Ngữ cảnh lượt 2 không phụ thuộc lượt 1, kể cả trạng thái toàn cục `H.CFG`. Câu trả lời cuối vẫn do luật K1 (P2) quyết.
  - Vì vậy trên holdout6 S không có rủi ro Perf, với điều kiện runner tái dùng đúng câu trả lời K1.
  - Chỉ có hai đường làm Perf khác K1: (1) lỗi hạ tầng; (2) cài thêm việc "giữ lượt 2 thừa khi tốt hơn" mà A nêu ở §5 của A. Việc (2) **không** thuộc S-J60.
- **Oracle S (gate hoàn hảo):** dev4 có 8,7% câu chạy lượt 2, p95 6,35 → 4,59 s; holdout3 6,08 → 4,60 s. **Lợi ích về p95 vẫn còn dù tỉ lệ lượt 2 chỉ khoảng 9%.** Nếu holdout6 có dưới khoảng 5% câu chạy lượt 2 thì p95 không còn do lượt 2 quyết định, và S gần như không lợi gì.
- **Rủi ro còn lại:**
  1. Độ trễ Jev mới đo từ máy local ở VN. **Chưa đo từ Workers.**
  2. τ được chọn trên pilot 24 câu. Tuy vậy, mọi τ từ 0,5 đến 0,8 đều cho Δp95 < −1 s, nên kết quả không phụ thuộc vào một ngưỡng hẹp.
  3. Chi phí ở τ = 0,5 là 0,0044, sát trần 0,005. **Nên chọn τ = 0,7**, chi phí còn dư khoảng 0,0013.
  4. CI của holdout4 chạm 0, vì chỉ có 10 câu chạy lượt 2.
- **Kết luận của C:** S là ứng viên hợp lệ để chấm theo nhánh "Perf hòa và p95 giảm rõ".
- **Ngưỡng τ:** vòng 2 của A đề xuất **S-J60** (τ = 0,6), chọn trên calib bằng luật ghi trước: p95 thấp nhất với USD calib ≤ 0,0035. C kiểm lại [ƯT]:
  - h4+h5: p95 5,31 s, Δ −1,94 [−2,35; −1,03], 0,00382 USD;
  - holdout5: p95 5,23 s, 0,00394 USD;
  - khớp số của A (5,29 s / 0,00382).
- Khi xếp tốc độ trước chi phí, τ = 0,6 hợp lý hơn τ = 0,7. **C đồng ý với S-J60.**
- **Phát hiện mới của A:** Jev **không hoàn toàn tất định** (`miss_en` 0,51 / 0,47 / 0,45 với cùng một state). PREREG xử lý bằng cách gọi một lần, dùng cache, và báo thêm kết quả ở τ 0,5 và 0,7 để xem độ nhạy.
- **Lưu ý cho triển khai** (không thuộc rubric): S-J60 chạy hai lượt sinh song song ở khoảng 30–35% số câu (TP cộng FP). Cần xem giới hạn tốc độ (rate limit) của nhà cung cấp LLM.

### 2b. Các phương án khác đã bị loại vì vượt 0,003, xét lại
| Phương án | Chi phí mới [ƯT] | Đánh giá lại |
|---|---|---|
| A: S τ = 0,5 / 0,8 / 0,9 | 0,0044 / 0,0032 / 0,0031 | qua trần. τ = 0,7 là điểm cân bằng (xem 2a) |
| A: gate hoàn hảo | 0,00304 | không thực hiện được, chỉ là trần |
| B: kích lượt 2 khi Điều Jev chọn chưa có trong ngữ cảnh (τ = 0,5) | khoảng 0,00304 | qua trần. Nhưng chỉ bắt được 5/19 câu thiếu ngữ cảnh, và nhãn của B (`suff1`) khác nhãn của A (câu K1 đã chạy lượt 2). Lợi Perf lạc quan +0,04, nhỏ hơn 2SE. Chỉ nên **ghép vào request của S** nếu A đo được AUC gộp tốt hơn rõ trên nhãn trig. Nếu không thì bỏ, để S đơn giản |
| B: E1 / E2 gọi **trước** LLM | không còn vướng chi phí | **vẫn loại**, vì chữ đầu +0,87 s, vượt mức +0,10 s. Trần mới không đổi chỗ này |
| C: Jev kiểm câu trả lời / thay P2 / bỏ lượt 2 | không liên quan | vẫn loại, vì lý do là Perf hoặc AUC chứ không phải tiền |

### 2c. Các điểm số liệu khác
- **Nhãn của A:** 23/48 câu trig là câu không có đáp án.
  - A đã báo AUC riêng cho câu có đáp án (0,80, so với s1 0,654). Đây là mức đúng phải nêu.
  - Độ dài câu hỏi bị A loại đúng, vì đó là dấu vết của người viết đề.
- **Mẫu test của A:** 28 câu dương và 60 câu âm ngẫu nhiên. FPR có SE khoảng ±0,05, nhưng chỉ ảnh hưởng tới chi phí (§2a). "Bỏ lượt 2 cho câu không có đáp án": τ = 0,3 được chọn trên 12 câu. Phương án này đã bị loại, tôi đồng ý.
- **Tỉ lệ ký tự trên token Jev:**
  - B ghi 1,6–1,8 ký tự/token, tôi ghi 3,26. Hai số không mâu thuẫn. Số của tôi là **tỉ lệ biên** khi hồi quy, đã tách phần cố định khoảng 130 token cho mỗi câu hỏi kèm instruction. Số của B là trung bình đã gộp phần cố định.
  - Khi dự toán, dùng: token ≈ ký tự/3,26 + khoảng 130 × số câu hỏi + criteria.
- **Số "0,56" của B:** tôi tính lại được 0,562. `perfq.py` in ra 1,225, vì tính theo mức tối đa 10 thay cho 9,25. 1,225 − 0,75 × 326/369 = 0,562. Khớp.
- **Chi phí Jev của S trên holdout6** (100 câu × khoảng 1.400 token): khoảng 0,006 USD [ƯT]. Số dư 0,054 USD đủ, vẫn trên sàn 0,03.

## 3. Đăng ký trước
Đã viết `docs/research/debate6/PREREG_holdout6.md`:
- **Bắt buộc:** K1 so với base, để xác nhận trên dữ liệu mới.
- **Có điều kiện:** S-J60 so với K1 theo nhánh "Perf hòa, p95 giảm rõ". "Giảm rõ" được ghi trước là cả hai điều sau:
  - Δp95 ≤ −0,5 s;
  - cận trên CI95 bootstrap < 0.
- Ngoài ra, bản ghi phải trùng K1 100%, và ràng buộc cứng dùng trần mới 0,005.
- Hash, kiểm tái tạo runner và trạng thái hội tụ ghi ở §4 dưới đây.

## 4. Kiểm runner `D6/final` của B [ĐO, 0 codex, 0 USD Jev]
- **Hash:** `FROZEN_d6.json` sha256 `0e790585…f5ba`. Tôi đối chiếu cả 20 hash với file trên đĩa: khớp. Bản sao trong `experiments/D6/C/final_check/` trùng từng byte với bản gốc.
- **Tái tạo** (bản sao, `--cache-only`, dev6):
  - base và K1: 4/4 file trùng 100% bản ghi với `D5/final/runs`.
  - dev6: 8,702 → 9,061, **ΔPerf +0,359 ± 0,079**, 0 câu kém đi.
  - Ràng buộc K1 [ƯT]: 0,00254 USD, p95 6,85 s.
- **S-J60** (Jev chỉ lấy từ cache của A, nên không có ledger và không tốn tiền):
  - bản ghi trùng K1 401/401 ở cả 2 mẫu, ΔPerf = 0;
  - state Jev trùng từng byte với A (124/124 câu trúng cache, `miss_en` bằng hệt);
  - chi phí/độ trễ của `score_final.py` cho kết quả **bằng chính xác** `a_model.simulate`: dev6 p95 6,851 → 5,345 s, CI [−1,72; −0,69].
- **Lỗi tôi tìm thấy (đã ghi vào PREREG §4.5):**
  - Trong lúc chấm holdout6, nếu số dư xuống dưới sàn 0,03 thì `jev.py` ném `BudgetExceeded`. Runner coi đó là lỗi Jev và cho câu đó đi đường K1, nên S-J60 **lặng lẽ thoái về K1**.
  - Cách xử lý: số dư phải ≥ 0,040 USD trước khi chạy. Sau khi chạy, `jev_errors` phải bằng 0; lỗi ở hơn 2% số câu thì chỉ chạy lại bước Jev.
  - Không sửa code, vì sửa thì phải đóng băng lại.
- **Từ chối holdout6 khi thiếu `--final`:** tôi kiểm bằng đọc code. Lệnh chạy thử bị hệ thống quyền chặn.

## 5. Trạng thái
**CONVERGED (phía C):** chấm holdout6 với **base, K1 (xác nhận) và S-J60 (ứng viên tốc độ)** theo `PREREG_holdout6.md`.

Hướng 3 (Jev quyết định trả lời hay từ chối, Jev kiểm câu trả lời) và việc Jev sắp lại khối: **không dùng Jev**.

Còn mở: chưa có `B_round2.md`. Nếu B phản đối S-J60 thì điều phối quyết.
