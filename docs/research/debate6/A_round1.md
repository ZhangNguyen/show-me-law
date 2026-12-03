# Debate 6, vòng 1, bên A: gate lượt 2 bằng Jev và mô hình độ trễ

Ngày 2026-12-02. Vai: hướng 1 (Jev quyết định sớm có chạy lượt 2 không, gọi song song, p50/p95/chữ đầu).
Code và dữ liệu: `experiments/D6/A/` (`a_data.py`, `a_model.py`, `a_jev.py`, `a_eval.py`, `data_dev6.json`, `jev_out_*.json`, `jev_ledger.jsonl`).
**Chi Jev: 0,007436 USD / trần 0,015** (136 lần gọi, ledger). **0 lời gọi codex** (không có ứng viên đủ nghiêm túc để chạy LLM).

## Kết luận ngắn
**Không có ứng viên Jev nào trong hướng 1 đáng chấm trên holdout6.** Jev phân biệt khá tốt (AUC 0,86, vượt mốc 0,68–0,70), nhưng ràng buộc tiền là chỗ chặn:
K1 đã ở 0,00288 USD/câu trên holdout5, trần là 0,003. Mỗi lượt 2 chạy đầu cơ mà hóa ra thừa tốn khoảng 0,0035 USD.
Vì vậy ngay cả một gate **hoàn hảo** cũng vượt trần trên holdout5 (0,00304). Mọi ngưỡng Jev thật đều vượt trần trên h4+h5.

## 1. Tái tạo K1 [ĐO]
- Tôi chép runner `D5/final` sang `D6/A` (mở holdout5 vì nó đã thuộc dev6, và thêm retry khi `os.replace` bị Windows khóa file). Sau đó chạy `--cache-only` base và K1 trên dev4, holdout3, holdout4, holdout5, mỗi cấu hình 2 mẫu.
- 1604/1604 bản ghi trùng với `D5/final/runs` (bỏ qua `t_det_ms`). Không có lời gọi codex mới.
- holdout5: Perf 8,152 → **8,732, ΔPerf +0,581 ± 0,186**, USD 0,00288, p50 3,855 s, p95 7,246 s, chữ đầu 2,575 s. Khớp `11_debate5_result.md`.
- dev6 (401 câu): Perf 8,702 → 9,061, ΔPerf +0,359 ± 0,079, tỉ lệ chạy lượt 2 là 11,2%, USD 0,00254, p95 6,85 s.
- `a_model.py` dựng lại đúng mô hình ràng buộc của `score_final.constraints` (có assert khớp số K1 holdout5). Tôi dùng nó cho mọi số [ƯT] bên dưới.

## 2. Nhãn có sẵn, 0 LLM [ĐO]
- Nhãn `trig` = K1 chạy lượt 2 ở ít nhất một mẫu. Có **48/394 câu** (bỏ 7 câu bị cổng s1 chặn trước LLM). 6 câu lệch giữa 2 mẫu luna.
- **23/48 câu trig là câu không có đáp án.** Lượt 2 không bao giờ giúp ở nhóm này: ΔPerf theo câu bằng 0.
- Ở 25 câu trig có đáp án, lượt 2 giúp 22 câu (ΔPerf theo câu +4 đến +9,25). Không câu nào kém đi.
- Mốc 0-LLM để đoán `trig`: −s1 đạt AUC 0,787 (calib = dev4+h3) và 0,673 (test = h4+h5). Độ dài câu đạt 0,32–0,41 (ngược chiều, vì câu không có đáp án thường ngắn).

## 3. Jev: state, câu hỏi, AUC
State: câu hỏi cộng nhãn văn bản/Điều và 160 ký tự đầu của mỗi khối lượt 1 (tối đa 12 khối). Với khối "toàn văn/phần đầu", tôi bỏ quốc hiệu, số, ngày để bắt đầu từ tiêu đề.
Kết quả khoảng 2,6 KB, khoảng 1300–1400 token, xa ngưỡng 32 KB. Nhiều câu hỏi được gộp trong một request, nên state chỉ tính tiền một lần.

| Bước | Mẫu | Biến thể | Kết quả |
|---|---|---|---|
| Pilot (calib, 12 dương + 12 âm) | 24 | 4 khóa: `suff_vi`, `suff_en`, `miss_en`, `cov_en` | AUC 0,73 / 0,73 / **0,785** / 0,77; s1 trên cùng mẫu đạt 0,85 [ĐO] |
| State gọn (80 ký tự, 10 khối, khoảng 890 token) | 24 | `miss_en`, `cov2` | AUC 0,62 / 0,28: **bỏ**, vì rút state làm mất tín hiệu [ĐO] |
| **Test (h4+h5, đủ 28 dương + 60 âm ngẫu nhiên)** | 88 | `miss_en`, `suff_en`, `cov_en` (chọn từ pilot) | **AUC `miss_en` 0,857**, `suff_en` 0,842, `cov_en` 0,767; **s1 0,708**. Riêng câu có đáp án: 0,802 so với s1 0,654 [ĐO] |

`miss_en` = "Câu hỏi có cần văn bản/chủ đề KHÔNG nằm trong các khối truy hồi không". Đã thử 5 khóa và 2 kiểu state. Mẫu âm của test được lấy ngẫu nhiên nên AUC không lệch, nhưng tỉ lệ FP phải ngoại suy (xem §4).
**Độ trễ Jev [ĐO]** (136 lần gọi từ VN, 4 luồng, khoảng 1300 token, 3–4 khóa): p50 0,845 s, p95 0,93 s, max 2,06 s.
**Chi phí Jev [ĐO]:** 5,9e-5 USD/câu với state trên. Con số này bằng 2% chi phí K1, nhưng bằng **49% phần còn trống dưới trần** trên holdout5 (0,00012).

## 4. Các thiết kế đã mô hình hóa [ƯT] (hằng số rubric 06, độ trễ Jev lấy từ ledger)
**S: đầu cơ lượt 2.** Jev chạy song song với lượt 1 từ t = 0,2 s. Nếu Jev gắn cờ, lượt 2 bắt đầu ngay ở t ≈ 1,1 s. Câu trả lời cuối vẫn theo đúng luật K1, nên **Perf giống hệt K1** vì prompt không đổi. Chữ đầu không đổi, vì Jev trả về trước chữ đầu của lượt 1 (khoảng 2,5 s).

| h4+h5 (176 câu) | TPR | FPR | p95 | USD/câu | Qua trần 0,003? |
|---|---|---|---|---|---|
| K1 | – | – | 7,25 | 0,00284 | có |
| `miss_en` ≥ 0,7 | 0,68 | 0,150 | 5,50 | 0,00348 | **không** |
| `miss_en` ≥ 0,8 | 0,57 | 0,083 | 6,08 | 0,00323 | **không** |
| `miss_en` ≥ 0,9 | 0,43 | 0,050 | 6,65 | 0,00310 | **không** |
| `miss_en` ≥ 0,93 | 0,39 | 0,033 | 6,78 | 0,00304 | **không** |
| gate hoàn hảo (biết trước `trig`) | 1 | 0 | 5,21 (h5) | **0,00304 (h5)** | **không**: luna lệch giữa 2 mẫu, nên có câu gắn cờ đúng ở mẫu này lại thừa ở mẫu kia |

- Muốn giảm p95 rõ trên tập giống holdout5 (15% câu chạy lượt 2), cần bắt được ≥ 70% số câu trig với FPR ≤ 2%. Jev chưa tới mức đó.
- Trên dev6 (K1 0,00254), `miss_en` ≥ 0,9 ước tính khoảng 0,0028 USD và p95 giảm khoảng 0,6 s, tức là qua trần. Nhưng holdout6 có thể đắt như holdout5, nên rủi ro bị loại cao.
- **S chỉ khả thi nếu ứng viên khác giải phóng ≥ 0,0007 USD/câu** (ví dụ ngữ cảnh lượt 1 hoặc lượt 2 gọn hơn, thuộc phần của B). Khi đó `miss_en` ≥ 0,7 cho p95 7,25 → khoảng 5,5 s mà Perf không đổi.

**Bỏ lượt 2 cho câu không có đáp án.** Lượt 1 báo thiếu và Jev cho `cov_en` < 0,3 thì từ chối ngay. Ngưỡng 0,3 chọn trên 12 câu trig của pilot.
- Trên test: bỏ được 5/10 câu không có đáp án, **mất 0/18 câu có đáp án đã được lượt 2 cứu** [ĐO]. Nâng ngưỡng lên 0,5 thì bỏ được 8/10, vẫn mất 0.
- Trần lợi ích khi biết trước câu nào không có đáp án: h5 0,00288 → 0,00269 USD (−7%), **p95 không đổi** (7,25). Đuôi p95 là các câu trig có đáp án.
- Gọi Jev song song cho mọi câu thì lãi ròng chỉ khoảng −1,4% chi phí. Gọi Jev sau lượt 1 (chỉ cho câu trig) thì lãi ròng khoảng −3%, nhưng cộng thêm khoảng 0,85 s vào chính các câu tạo đuôi p95.
- Mốc miễn phí độ dài câu hỏi đạt AUC 0,98 cho nhãn này, nhưng đó là đặc điểm của người viết đề (câu không có đáp án thường ngắn). **Loại**: lợi ích không rõ, rủi ro Perf trên holdout6.

**Bắt câu trả lời sai mà không từ chối** (Jev gắn cờ câu lượt 1 vẫn giữ nhưng J thấp). AUC 0,60–0,64 trên 71 câu (14 câu J thấp) [ĐO]. Thêm nữa, mỗi lượt 2 thêm lại tốn 0,0035 USD. **Loại.**

**E: bắt đầu lượt 2 sớm bằng regex trên luồng chữ của lượt 1** (không dùng Jev, 0 LLM, không đổi prompt).
- Câu trả lời lượt 1 mở đầu bằng "Ngữ cảnh … không / Không đủ / Chưa đủ …". Regex bắt được 59/90 lượt trig, FP 5/698 [ĐO].
- Ước tính p95 h5 7,25 → 6,93 s, +0,00001 USD [ƯT]. Mức giảm nhỏ, chưa phải "giảm rõ". Ghi lại để vòng 2 cân nhắc ghép.

## 5. Báo cáo theo yêu cầu brief
- Có đáp án và không có đáp án: xem §2 và §4. Jev mạnh ở câu không có đáp án (khác chủ đề hoặc địa phương). Với câu có đáp án, AUC 0,80.
- Đã soi và chưa soi: toàn bộ dev6 đã bị nhìn. Ngưỡng và khóa chọn trên pilot (calib). Test h4+h5 chỉ dùng để kiểm, không chỉnh lại theo nó.
- Số biến thể: 5 khóa câu hỏi, 2 kiểu state, 4 thiết kế (S, bỏ lượt 2, bắt câu sai, E).
- Hạn chế: test chỉ có 88 câu, tỉ lệ FP ngoại suy từ 60 câu âm. Ước tính chi phí lượt 2 đầu cơ dùng in_chars dựng lại 0-LLM và out_chars trung vị (250). Độ trễ Jev đo khi gọi 4 luồng từ máy local, chưa đo từ Workers.

## Đề xuất cho vòng 2
1. "Không dùng Jev để gate lượt 2" là kết luận mặc định của A, trừ khi B hoặc C chỉ ra phần tiền rảnh ≥ 0,0007 USD/câu. Khi đó S (`miss_en` ≥ 0,7, song song, Perf = K1) là ứng viên giảm p95, và A sẽ kiểm mô hình độ trễ và chi phí.
2. A sẵn sàng kiểm độc lập chi phí Jev trong ứng viên của B/C. Lưu ý chính: phải tính Jev cho **mọi** câu đi qua nó, và phải tính lượt 2 thừa theo **từng mẫu**.
