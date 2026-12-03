# Đăng ký trước: chấm mù holdout6 (debate 6)

Bên C viết ngày 2026-12-02, **trước khi bất kỳ ai mở `data/eval/holdout6*`**. Sau khi chạy, mọi chỗ làm khác bản này phải ghi ở §9 kèm lý do.

## 1. Cấu hình
| Tên | Định nghĩa | Trạng thái |
|---|---|---|
| **base** | M2-A-final, bge-m3, prompt v2, cách từ chối strict (`CONFIGS["base"]`) | bắt buộc |
| **K1** | base + P2 + R (`CONFIGS["K1"]`). Đây là cấu hình v1 đang dùng, giữ nguyên từ D5 | bắt buộc |
| **S-J60** | K1 cộng gate Jev song song (đặc tả của A, `A_round2.md` §2). Chi tiết ở dưới | **chấm**: A đề xuất, C đã kiểm toán và đồng ý, B đã đưa vào `FROZEN_d6.json`. Nếu `B_round2.md` phản đối thì điều phối quyết |

**Cách S-J60 chạy:**
- **Jev:** `typesafe/jev-1.14`, chạy song song với lượt 1, bắt đầu ở t = 0,2 s. Gọi cho mọi câu đã qua cổng s1.
- **State:** `a_jev.state(row, head=160, maxb=12)`, gồm câu hỏi, nhãn văn bản/Điều và 160 ký tự đầu của mỗi khối lượt 1 (tối đa 12 khối; khối "toàn văn/phần đầu" bỏ quốc hiệu, số, ngày).
- **Câu hỏi gửi Jev:** đúng 3 khóa `miss_en`, `suff_en`, `cov_en` của `QV` trong `experiments/D6/A/a_jev.py`. Chỉ `miss_en` dùng để quyết định.
- **Luật gắn cờ:** nếu `miss_en ≥ 0,6` và prompt lượt 2 khác prompt lượt 1, thì lượt 2 (ngữ cảnh R) bắt đầu ngay khi Jev trả về.
  - Jev lỗi, refusal hoặc quá 3 s thì coi như không gắn cờ, tức là đi đường K1.
- **Ngưỡng 0,6:** do A chọn trên calib dev4+h3 bằng luật ghi trước: "p95 thấp nhất với USD calib ≤ 0,0035". C kiểm lại trên h4+h5 bằng code riêng, được p95 5,31 s và 0,00382 USD, khớp số của A.
- **Câu trả lời hiển thị vẫn theo đúng luật K1:** lượt 1 quyết có dùng lượt 2 hay không, theo P2. Ngữ cảnh lượt 2 chỉ dựng từ câu hỏi (C đã kiểm trong `final_core.run_set`), nên prompt lượt 2 đầu cơ trùng từng byte với prompt lượt 2 của K1.
  - Hệ quả: **bản ghi câu trả lời của S-J60 phải trùng 100% với K1**. Chỉ thời điểm bắt đầu lượt 2 và chi phí là khác.
- **Jev không hoàn toàn tất định:** A đo được h5_md_12 cho `miss_en` 0,51 / 0,47 / 0,45 trong 3 lần gọi.
  - Mỗi câu holdout6 chỉ gọi **một lần**, có cache. Cờ đó dùng cho cả 2 mẫu.
  - Báo thêm kết quả ở ngưỡng 0,5 và 0,7 để xem độ nhạy. Hai số này chỉ để tham khảo, không dùng để quyết định.

Số mẫu: 2 mẫu luna (NONCE 0 và 1) cho mỗi cấu hình. LLM sinh là gpt-6-luna, effort low. Judge là gpt-6.1-sol. Cả hai gọi qua codex, chi phí 0 USD. Báo `refs=expand`.

## 2. Hash
- Runner là `experiments/D6/final/`. B tạo `FROZEN_d6.json` bằng `freeze.py`.
- **sha256 của `FROZEN_d6.json` = `0e7905851281d07ae6b6088f12e61983b3c725af971005bd62602bc0d710f5ba`.** Băm 20 file, gồm `common/jev.py`. Cấu hình trong file: base, K1, K2, S-J60 (τ = 0,6, 3 khóa, timeout 3 s).
- Hash `final_core.py` `37934aa8…87b7`, `run_final.py` `74435272…19ca`, `score_final.py` `60afeafe…a1d`. C đã đối chiếu lại cả 20 hash với file trên đĩa: khớp.
- `run_final.py holdout6` phải bị từ chối nếu thiếu `--final`. Khi có `--final`, `freeze.verify()` phải trả về rỗng.
- Đóng băng xong mà sửa bất kỳ file nào thì phải đóng băng lại, ghi vào §9, và C chạy lại phép kiểm tái tạo.

## 3. Kiểm tái tạo trước khi chạy (C, chỉ dùng cache, 0 lời gọi codex)
- `run_final.py dev5 base|K1 --cache-only` và `run_final.py holdout5 base|K1 --cache-only`.
- Phải trùng 100% bản ghi với `D5/final/runs`, bỏ qua `t_det_ms`.
- Perf phải ra đúng:
  - dev5: 8,885 → 9,170, **+0,285 ± 0,085**;
  - holdout5: 8,152 → 8,732, **+0,581 ± 0,186**.
- Nếu chấm S-J60: chạy hàm chi phí/độ trễ của runner trên h4+h5, với Jev lấy từ kết quả đã lưu của A (`jev_out_test.json`, 0 USD). Kết quả phải khớp số A và C đã đo:
  - p95 5,29–5,31 s;
  - USD 0,00382;
  - holdout5: p95 5,22–5,23 s, USD 0,00394.

## 4. Quy trình chạy (rút kinh nghiệm sự cố D5)
1. **Chỉ một tiến trình runner** trong suốt lượt chấm. Trước khi chạy, kiểm không còn tiến trình python hay codex nào của runner cũ.
2. Chạy lần lượt base rồi K1 (rồi S-J60, nếu có), không bao giờ song song. Cache LLM chỉ là cache của `D6/final`.
3. **Kiểm toàn vẹn sau khi chạy:** ở các câu không chạy lượt 2, câu trả lời của K1 phải trùng câu trả lời lượt 1 của base 100%. Nếu có S-J60 thì bản ghi của S-J60 phải trùng K1 100%. Lệch là lỗi hạ tầng → xử lý theo §7.
4. Jev chỉ gọi qua `common/jev.py`, với cache và ledger riêng trong `D6/final/`. Ghi độ trễ từng lần gọi.
5. **Số dư OpenRouter phải ≥ 0,040 USD ngay trước khi chạy S-J60.**
   - Lý do: `jev.py` ném `BudgetExceeded` khi số dư xuống dưới sàn 0,03. Runner bắt lỗi này như một lỗi Jev, rồi coi câu đó là **không gắn cờ**. Khi đó S-J60 lặng lẽ thoái về K1, và lượt chấm bị phí.
   - Sau khi chạy, `jev_errors` phải bằng 0. Nếu có lỗi vì tiền, mạng hoặc refusal ở hơn 2% số câu thì đó là lỗi hạ tầng (§7). Khi đó chỉ chạy lại **bước Jev** của S-J60: câu trả lời giữ nguyên từ cache, vì Jev không ảnh hưởng đến câu trả lời.

## 5. Chấm điểm
- Perf theo rubric 06 bằng `H2/protocol.py`: chấm theo từng câu, lấy trung bình 2 mẫu, rồi ghép cặp → ΔPerf ± SE (Miller).
- **Judge chấm lại một lần bằng nonce:**
  - Chạy sol một lần nữa, độc lập, trên các câu có câu trả lời khác nhau giữa hai cấu hình được so.
  - Báo Δ của cả hai lượt chấm.
  - Kết luận "thắng" phải đúng ở **cả hai lượt chấm**.
- Ràng buộc cứng [ƯT], theo mô hình `score_final.constraints` (rubric 06), cộng thêm tiền và độ trễ Jev **đo thật lúc chạy** (lấy từ ledger):
  - **≤ 0,005 USD/câu**, đã tính Jev (trần mới của người dùng);
  - p50 ≤ 5 s; p95 ≤ 10 s;
  - chữ đầu p50 ≤ K1 + 0,10 s.
- Độ trễ của S-J60 tính bằng mô hình `a_model.simulate` (mode `spec`), bản đóng băng trong `D6/final`. t_Jev là độ trễ **đo thật của từng câu** lúc chạy holdout6.
  - Câu bị gắn cờ và có chạy lượt 2: thời gian = max(kết thúc lượt 1, 0,2 + t_Jev + wall(lượt 2)).
  - FP: cộng tiền một lượt 2 thừa. Số ký tự vào dựng lại 0-LLM; số ký tự ra lấy trung vị lượt 2.
- Báo riêng các phần sau:
  - câu có / không có đáp án;
  - câu có / không chạy lượt 2;
  - số câu đổi, số câu kém đi;
  - J theo nhóm câu;
  - tỉ lệ chạy lượt 2;
  - TPR và FPR của Jev so với lượt 2 thật (chỉ với S-J60);
  - Δp95 kèm CI bootstrap, tính riêng trên các câu chạy lượt 2 (chỉ để báo, theo đề xuất của A).

## 6. Luật quyết định (luật mới của người dùng: Perf → tốc độ → chi phí)
**(a) K1 so với base** là lượt xác nhận, không đổi cấu hình v1:
- Nếu ΔPerf > 2SE ở cả hai lượt chấm thì ghi "xác nhận".
- Nếu |Δ| ≤ 2SE và Δ > 0 thì ghi "nhất quán nhưng chưa đủ mạnh".
- Nếu Δ < −2SE thì mở điều tra. **Không tự động bỏ K1.**

**(b) S-J60 so với K1** (chỉ khi S-J60 được chấm). S-J60 **thắng** khi thỏa cả 4 điều kiện:
1. Bản ghi câu trả lời trùng K1 100%, tức ΔPerf = 0. Nếu không trùng là lỗi hạ tầng, xử lý theo §7.
2. **p95 giảm rõ**, nghĩa là cả hai điều sau:
   - Δp95 (S-J60 − K1, trung bình 2 mẫu, [ƯT]) ≤ **−0,5 s**;
   - cận trên CI95 của bootstrap ghép cặp (2.000 lần lấy lại theo câu, cùng seed 0, trên wall trung bình 2 mẫu) **< 0**.
3. Qua mọi ràng buộc cứng ở §5.
4. p50 và chữ đầu p50 của S-J60 không tăng quá 0,10 s so với K1.

Nếu trượt bất kỳ điều kiện nào thì giữ K1. S-J60 không thể thắng nhờ chi phí, vì chi phí của S-J60 luôn cao hơn K1.

## 7. Lỗi hạ tầng
- Chỉ được dựng lại **từ cache, với đúng prompt**. Sau đó chấm lại toàn bộ, và báo cả kết quả lúc chạy lẫn bản đã sửa.
- Nếu Jev lỗi (refusal, timeout) ở một câu thì coi như không gắn cờ (fail closed = đường K1). Vẫn tính độ trễ đã chờ, và ghi số câu bị lỗi.

## 8. Dự báo ghi trước
[ƯT], dựa trên dev6 (đã soi): dev5 +0,285 ± 0,085, holdout5 +0,58 ± 0,19, dev6 +0,359 ± 0,079.
- **K1 − base:** ΔPerf trong khoảng **+0,15 đến +0,55**, điểm giữa +0,35. Xác suất vượt 2SE khoảng 60–70% với khoảng 100 câu. Lợi ích chủ yếu đến từ câu chạy lượt 2 và nhóm multi_doc. 0 câu không có đáp án bị lọt, ngoài các câu lỗi nhãn kiểu `ho_un_04`.
- **S-J60 − K1:**
  - ΔPerf = 0 (theo cấu trúc).
  - Nếu tỉ lệ chạy lượt 2 của K1 trên holdout6 ≥ 8%: Δp95 khoảng **−1,2 đến −2,1 s**, USD khoảng 0,0035–0,0042, Jev khoảng 5,5e-5 USD/câu, TPR khoảng 0,75–0,8, FPR khoảng 0,25–0,35.
  - Nếu tỉ lệ < 5%: Δp95 khoảng 0, và S-J60 trượt luật (b)2.
  - Rủi ro chính: độ trễ Jev từ Workers chưa đo; FPR cao hơn thì chi phí tăng (trần 0,005 chịu được FPR khoảng 0,55 trên tập kiểu holdout5).
- Tổng tiền Jev cho lượt chấm: khoảng 0,0055 USD nếu có S-J60 (khoảng 100 câu × 1 lần gọi, dùng cache cho cả 2 mẫu), ngược lại là 0.

## 9. Nhật ký (điền khi đóng băng và khi chạy)
- sha256 `FROZEN_d6.json`: `0e790585…f5ba` (B đóng băng, 2026-12-02).
- **Kết quả kiểm tái tạo (§3), C chạy ngày 2026-12-02 [ĐO], 0 lời gọi codex, 0 USD Jev (không tạo ledger):**
  - **Cách chạy:** dùng bản sao runner cùng hash trong `experiments/D6/C/final_check/`, với `run_final.py dev6 base|K1 --cache-only` và `S-J60 --cache-only --jev-cache-only --jev-cache <seed A>`. Script đối chiếu là `verify_d6.py`, kết quả ở `verify_d6.json`.
  - **base, K1:** 4/4 file trùng 100% bản ghi với `D5/final/runs` (401/401 mỗi file; so answer, cited_refs, abstain, retrieved_refs, pass2, insufficient và in/out chars).
  - **Perf** (`score_final.py`, judge sol của D5): dev6 8,702 → 9,061, **ΔPerf +0,359 ± 0,079**, 0 câu kém đi, tỉ lệ chạy lượt 2 11,2%. Khớp số A đã báo; tập con dev5 và holdout5 khớp §3.
  - **S-J60:** bản ghi câu trả lời **trùng K1 401/401 ở cả 2 mẫu**, ΔPerf = 0,000.
  - **State Jev của runner trùng từng byte với A:** 124/124 câu A đã gọi đều trúng cache, `miss_en` bằng hệt. 270 câu A chưa gọi được ghi là lỗi cache, nghĩa là không gắn cờ.
  - **Chi phí/độ trễ của runner = `a_model.simulate` của A, khớp chính xác:** dev6 p95 6,851 → 5,345 s, CI [−1,72; −0,69]. USD 0,00277 ở đây là cận dưới, vì 270 câu không có điểm Jev nên không tính tiền FP.
  - Runner từ chối holdout6 khi thiếu `--final` (C kiểm bằng đọc code; lệnh chạy thử bị hệ thống quyền chặn, như ở D5).
- Chỗ làm khác bản đăng ký: chưa có.

### Nhật ký chạy (điều phối, 2026-12-02)
- **Đầu vào đã khóa:** holdout6 có sha256 `2e82a479…58c8` (100 câu). `FROZEN_d6` có sha256 `0e790585…f5ba`, khớp; `freeze.py --check` báo OK.
- **Kiểm trước khi chạy:** không còn tiến trình runner LegalRAG nào đang chạy. Số dư OpenRouter là 0,0523 USD, đạt mức ≥ 0,040.
- **Cách chạy:** `D6/final/run_h6.sh`, một tiến trình, theo thứ tự base → K1 → S-J60, từ 16:33 đến 16:54. Không lần nào phải thử lại.
- **Kiểm toàn vẹn [ĐO]:**
  - Bản ghi S-J60 trùng K1 100/100 ở cả 2 mẫu.
  - Ở các câu không chạy lượt 2, câu trả lời của K1 trùng base 89/89 ở cả 2 mẫu.
  - Jev lỗi 2 câu ở mẫu 0 (`h6_sg_01`, `h6_pa_01`) và 0 câu ở mẫu 1. Câu lỗi không được lưu vào cache, nên mẫu 1 gọi lại và thành công; vì vậy cờ của 2 câu này khác nhau giữa 2 mẫu. Tỉ lệ lỗi là 2% ở mẫu 0, trung bình 1%, không vượt ngưỡng > 2% ở §4.5.
- **Jev:** 100 lần gọi, tốn 0,00593 USD. Độ trễ p50 0,87 s, p95 1,00 s.
- **Chấm lại bằng nonce:** `rejudge_h6.py` (sol, nonce 7) chấm lại base so với K1 trên 12 cặp có câu trả lời khác nhau. ΣΔJ là 15 ở cả hai lượt chấm, nên ΔPerf không đổi. S-J60 so với K1 không có câu nào khác nhau, nên không cần chấm lại.
- **Chỗ làm khác bản đăng ký:** không có. Script chấm lại là bản sao của `rejudge_h5.py`, không nằm trong FROZEN, và chỉ đọc file run/judge.
