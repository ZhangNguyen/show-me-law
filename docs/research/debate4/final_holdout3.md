# Debate 4: chấm cuối trên holdout3 mù

Ngày 2026-11-30, người chấm là bên B.

**Dữ liệu và cách chạy**
- Tập chấm: `data/eval/holdout3_blind.jsonl`, 48 câu (42 câu có đáp án, 6 câu không có đáp án).
- Script: `experiments/H2/run_final_h3.py`. sha256 = `4780fe95…ba1f4e`, trùng với hash đã đăng ký trước trong `B_round2.md`.
- 3 cấu hình đóng băng (M2-A-final, M4f, M4g), mỗi cấu hình 2 mẫu. Sinh câu trả lời bằng gpt-6-luna, chấm (judge) bằng gpt-6.1-sol, cả hai qua codex. Chi phí 0 USD.

**Kết quả thô**
- `experiments/H2/runs/final_holdout3.json`: số tổng.
- `final_holdout3_run{1,2}.log`: log hai lần chạy.
- `final_holdout3_perq.txt`: kết quả từng câu.
- File run: `experiments/H/runs/e06{final,m4f,m4g}_s{0,1}_M2_holdout3.*`.

## Trình tự và tính toàn vẹn

1. **17:49:38**
   - `H/freeze_d4.py --check` báo OK: 18 file, 3 cấu hình không đổi.
   - `run_final_h3.py --check` báo 0 file đổi.
2. **Lần chạy 1 (17:49–17:58) dừng ở M4g mẫu 0, có 12/48 bản ghi lỗi** ("File is not a zip file").
   - Nguyên nhân: SUBQ gọi `qembed` song song trong 4 luồng. Các luồng cùng ghi đè `H/qemb_06b.npz` (cache embedding câu hỏi) nên file bị hỏng. Đây là lỗi race I/O của cache, không phải lỗi logic.
   - Hai cấu hình M2-A-final và M4f đã chạy xong trước đó, 0 lỗi.
3. **Khắc phục, không sửa code đóng băng:**
   - Cất file hỏng thành `qemb_06b.npz.corrupt_20261130_1758`.
   - Khôi phục cache từ bản của H2.
   - Làm nóng cache bằng 1 luồng cho 144 câu hỏi và câu hỏi con của holdout3, nhúng bằng Ollama qwen3-0.6b.
   - Kiểm tính tất định: với cả M2-A-final và M4f, độ dài prompt dựng lại trùng 45/45 câu với run đã lưu.
   - Bỏ file M4g mẫu 0 bị lỗi (cất thành `.err12`), rồi chạy lại.
4. **Lần chạy 2 (18:00–18:04):** M4g mẫu 0 và 1, rồi judge sol cho 6 file. Kết quả **0 bản ghi lỗi** ở cả 6 file, judge không thiếu câu nào. `t_det` đo lại trong cùng một tiến trình.
5. **Không sửa code hay cấu hình sau khi đã thấy holdout3.** Phần chẩn đoán bên dưới chỉ đọc lỗi.

## Kết quả

Ký hiệu: **[ĐO]** là số đo trực tiếp, **[ƯT]** là số ước tính.

| | **M2-A-final** | M4f | M4g |
|---|---|---|---|
| **Total gốc** ± SE [ƯT] | **8,42 ± 0,17** | 8,41 ± 0,18 | 8,31 ± 0,18 |
| Total-sửa (R1) | 8,42 | 8,41 (R1 đạt) | 8,31 (R1 đạt) |
| Total − 2SE | 8,07 | 8,06 | 7,96 |
| Total từng mẫu | 8,46 / 8,37 | 8,41 / 8,41 | 8,25 / 8,38 |
| Perf [ĐO] | 8,75 | **8,91** | 8,82 |
| A / B / R | 0,867 / 0,803 / 0,952 | 0,893 / 0,821 / 0,952 | 0,881 / 0,805 / 0,952 |
| U (U_unans / false_abs) | 0,964 (1,00 / 0,071) | 0,964 (1,00 / 0,071) | 0,958 (1,00 / 0,083) |
| J | 0,851 | 0,869 | 0,863 |
| Cost / Time [ƯT] | **8,10 / 8,06** | 7,87 / 7,97 | 7,71 / 7,90 |
| USD/câu [ƯT] | 0,00193 | 0,00210 | 0,00221 |
| Đủ ngữ cảnh [ĐO] | 36/42 | **39/42** | 39/42 |
| Token ngữ cảnh TB / p90 [ĐO] | 6932 / 10896 | 7608 / 11994 (+10%) | 8081 / 12502 (+17%) |

**So cặp (R2):**

| Cặp | ΔPerf ± SE | ΔTotal ± SE |
|---|---|---|
| M4f so với M2-A-final | +0,15 ± 0,33 (hòa, 9 câu đổi) | −0,005 ± 0,17 (hòa) |
| M4g so với M2-A-final | +0,07 ± 0,31 (hòa) | −0,10 ± 0,15 (hòa) |
| M4g so với M4f | −0,08 ± 0,10 (hòa) | −0,10 ± 0,05 (hòa sát mức 2SE, nghiêng về M4g kém hơn) |

**Theo nhóm.** Perf/câu, so cặp M4f so với M2-A-final. Mỗi nhóm có n nhỏ, nên chỉ dùng để mô tả.

| Nhóm (n) | M2-A-final → M4f | Đủ ngữ cảnh | Câu quyết định |
|---|---|---|---|
| multi_hop (12) | +0,68 ± 0,67 | 10 → 11 | h3_mh_04 +7,9; mh_06 +1,3; mh_01 −0,9 và mh_09 −0,4 (J dao động) |
| multi_doc (10) | +0,60 ± 0,60 | 9 → 10 | h3_md_10 +6,0 (lấy thêm 17/2026/TT-BNNMT) |
| paraphrase (8) | +0,06 ± 0,66 | 5 → 6 | pa_06 +3,75; pa_04 −3,25 |
| table_appendix (6) | **−1,38 ± 1,38** | 6 → 6 | h3_ta_04 −8,25 |
| validity_reasoning (6), unanswerable (6) | 0 | = | — |
| **Văn bản mới, ngoài gold dev4 (7)** | **−0,46 ± 0,46** | 5 → 5 | h3_pa_04 |

## Chẩn đoán lỗi (đọc sau khi đã có số)

**Các câu được lợi**, đều đúng nhóm M4 nhắm tới:
- h3_mh_04: M2-A-final không trích được gì (J = 0). M4f lấy được Điều 58 và 59 của 13/VBHN-BXD, J = 2/2.
- h3_md_10: thêm 17/2026/TT-BNNMT Điều 2.
- h3_pa_06: lấy được Điều 10 của 75/2026/NĐ-CP.
- h3_mh_06: lấy được Điều 53.

**Các câu bị thiệt**, cả hai đều do M4 làm thay đổi bước verify/abstain chứ không phải lỗi truy hồi:
- **h3_ta_04:** câu trả lời của M4f đúng, nhưng 2 claim không qua verify, nên abstain và nhận A = J = 0 ở cả 2 mẫu.
  - Ngữ cảnh chỉ khác ở một chỗ: EFFECT2 thay khối "Điều 3, thi hành" (179 ký tự) bằng khối "Điều 2, hiệu lực" (58 ký tự).
  - Đúng như rủi ro B nêu ở vòng 1: đủ ngữ cảnh chưa phải là Perf.
- **h3_pa_04** (văn bản mới, câu chỉ trả lời được một phần): M4f bật cờ `insufficient`. M2-A-final trả lời một phần và có J = 1.

## Kết luận

1. **Total ≥ 8:**
   - Cả 3 cấu hình đều ≥ 8, theo cả Total gốc lẫn Total-sửa, và R1 đều đạt.
   - Tính cả cận dưới Total − 2SE: chỉ **M2-A-final (8,07)** và **M4f (8,06)** còn ≥ 8. M4g xuống 7,96.
   - Lưu ý: Cost và Time là [ƯT].
2. **Không có ΔPerf thật.**
   - M4f: +0,15 ± 0,33. M4g: +0,07 ± 0,31. Cả hai đều nằm trong 2SE.
   - Đủ ngữ cảnh tăng 36 → 39/42 [ĐO] nhưng chỉ chuyển thành Perf ở 4 câu. Hai câu bị mất ở bước verify/abstain đã xóa gần hết phần lợi.
   - Phần Cost/Time bị mất (−0,08 Total, do token +10%) bù đúng phần Perf tăng, nên ΔTotal ≈ 0.
3. **Khuyến nghị, theo luật đã đăng ký trước** (đổi cấu hình chỉ khi R1 đạt và ΔTotal-sửa > 2SE): **giữ M2-A-final làm mặc định.**
   - **Bỏ M4g (SUBQ):** tốn thêm token, Total thấp hơn M4f khoảng 2SE, không có lợi nào.
   - **M4f để làm ứng viên:**
     - Tín hiệu dương ở multi_hop và multi_doc là nhất quán với dev4.
     - Ở nhóm văn bản mới và table_appendix, mỗi nhóm bị mất 1 câu do abstain.
     - Trước khi bật lại M4f, cần làm cho verify/abstain ổn định hơn khi ngữ cảnh đổi. Ví dụ: XREF2 chỉ *thêm* khối, không *thay* khối Điều hiệu lực.
     - Sau đó đo trên một bộ mù mới có n lớn hơn. Với n = 42, SE của ΔPerf khoảng 0,3, nên phải có ΔPerf ≥ +0,7 mới phân xử được.
   - **Holdout3 coi như đã dùng xong.**

**Hạn chế:**
- n = 48 và chỉ có 2 mẫu.
- Cost/Time là [ƯT]: giá flash-lite, token tính bằng ký tự/3, độ trễ giả định.
- Ground truth của holdout3 chỉ do một agent kiểm (verify PASS).
- Trong 7 câu "văn bản mới", 5 câu thuộc nhóm paraphrase.
