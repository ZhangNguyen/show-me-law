# Debate 4, vòng 2: bên B (phản biện)

Ngày: 2026-11-30. B mới thay B cũ, tiếp từ vòng 2.

**Ràng buộc đã giữ:**
- 0 LLM, không OpenRouter, không codex. Không đọc `C:\AI\RAG` hay `04_method_debate.md`.
- **Chưa mở `holdout3_blind.jsonl`.** Lần chạy "dry-run" của `run_final_h3.py` từ chối tập này bằng assert.
- Code H của A chỉ được đọc và gọi. Không sửa `H2/ctxsuff.py` và `H2/protocol.py`, vì cả hai nằm trong hash đóng băng của A.

**Nhãn số liệu:**
- [ĐO]: độ đủ ngữ cảnh, token prompt (ký tự/3), Perf trên các run cũ.
- [ƯT]: Cost, Time, Total.

**File:**
- `experiments/H2/sens_d4.py`, kết quả ở `runs/sens_d4.{txt,json}`.
- `experiments/H2/run_final_h3.py`, kết quả ở `runs/final_dryrun_dev.txt` và `runs/final_mathcheck_holdout2.txt`.

## 1. Nguồn gốc các ngưỡng M4f và độ nhạy

**Nguồn gốc của từng ngưỡng.** Tôi đối chiếu `A_round1.md`, `H/d4_suff.py` (CONFIGS) và `06_retrieval_methods_scored.md`.

| Tham số | Giá trị | Chọn ở đâu | Có quét trên câu ho/h2 đã soi không? |
|---|---|---|---|
| `WHOLE_S1` (= `S1_LOW`) | 0,57 | Doc 06: "ngưỡng G − 0,05", suy từ dev v2+complex trước khi có holdout | **Không** (dùng lại ngưỡng cũ). Nhưng *cơ chế* WHOLE_LOW được thêm sau khi đọc lỗi ho_ta_02. |
| `WHOLE_MAX` | 30 000 ký tự | Đặt tay, `d4_suff.py` không có biến thể nào | Không |
| `XREF_MAX` / `XREF_CAP` / `EXP_BUDGET` | 2 / 1500 / 4500 | Quét trên **dev4 có cả ho/h2** (`M4d_cap1500`, `M4d_cap1000`, `M4d_max2`) | **Có**, chọn giá trị nhỏ nhất chưa làm mất câu |
| `XREF_RANK`, `XREF_FULL` | bật | Thêm theo thứ tự M4e → M4f sau khi xem câu thiếu | Có (ở mức cơ chế) |

**Độ nhạy khi đổi một nấc** [ĐO]. Dùng code H, thước `ctxsuff`, trên 161 câu có đáp án của dev4. Hai cột "dev-gốc" và "ho+h2" tách theo nguồn câu hỏi:
- **dev-gốc** = v2 + complex, 95 câu. Các câu này chưa từng bị soi lỗi từng câu theo kiểu holdout.
- **ho+h2** = holdout + holdout2, 66 câu. Các câu này đã bị soi lỗi từng câu.

| Biến thể | Tổng | dev-gốc | ho+h2 | Câu đổi so với M4f | Token TB / p90 |
|---|---|---|---|---|---|
| **M4f** | **153** | 95/95 | 58/66 | — | 6687 / 12208 |
| WHOLE_S1 0,47 / 0,52 | 152 / 152 | 95 | 57 | −ho_ta_02 | 6667 / 6677 |
| WHOLE_S1 0,62 / 0,67 | 153 / 154 | 95 | 58 / 59 | 0,67: +ho_md_02 | 6739 / 6851 |
| WHOLE_MAX 15k / 20k / 40k / 60k | 153 (cả 4) | 95 | 58 | 0 | 6665 … 6857 |
| XREF_MAX 1 / 3 | 152 / 153 | 95 | 57 / 58 | 1: −ho_mh_04 | 6510 / 6766 |
| XREF_CAP 1000 / 2000 | 152 / 153 | 94 / 95 | 58 | 1000: −nodoc_035 | 6594 / 6787 |
| EXP_BUDGET 3000 / 6000 | 153 / 153 | 95 | 58 | 0 | **6624 / 11932** · 6733 |
| XREF_RANK tắt | 153 | 95 | 58 | **0** | 6647 / 12053 |
| XREF_FULL tắt | 152 | 95 | 57 | −h2_pa_08 | 6671 |
| EFFECT2 tắt | 150 | 95 | 55 | −h2_vr_01, h2_vr_04, ho_ta_05 | 6539 |
| XREF2 tắt | 149 | 94 | 55 | −h2_mh_04, h2_pa_08, ho_mh_04, nodoc_035 | 6204 |
| WHOLE_LOW tắt | 152 | 95 | 57 | −ho_ta_02 | 6656 |
| M4f+SUBQ (= M4g) | 155 | 95 | 60 | +h2_md_04, h2_md_06 | 7177 / 12445 |
| M2-A-final | 145 | 94 | 51 | — | 6014 / 10209 |

**Kết luận phần 1:**
- **Tham số số ổn định.** Đổi ±1 nấc làm thay đổi tối đa 1 câu và token tối đa ±3%. Như vậy overfit ở mức *tham số* là thấp.
- **XREF_MAX và XREF_CAP nằm ở mép dưới của vùng phẳng.** Giảm một nấc là mất câu (ho_mh_04, nodoc_035). Trên văn bản mới, chúng dễ hụt nhẹ, nhưng nới lên chỉ tốn khoảng +80–100 token.
- **Hai tham số thừa:**
  - `EXP_BUDGET` 4500 thừa: 3000 vẫn giữ 153 câu và rẻ hơn (p90 −276 token).
  - `XREF_RANK` không cứu câu nào.
- **Overfit thật nằm ở mức cơ chế:**
  - 7/8 câu M4f lấy thêm thuộc ho/h2 đã soi.
  - WHOLE_LOW và XREF_FULL, mỗi cờ chỉ có đúng 1 câu đã soi đỡ (ho_ta_02 và h2_pa_08).
  - WHOLE_LOW còn nằm sát ngưỡng: s1 0,52 là mất câu đó.
- **Không đề nghị sửa sau khi đã đóng băng.** Phải đổi thì phải đóng băng lại trước khi mở holdout3.

## 2. Đủ ngữ cảnh: M2-A-final so với M4f (và M4g), tách theo nguồn câu [ĐO]

So cặp từng câu. SE = độ lệch chuẩn của hiệu 0/1 chia √n.

| Tập | n | M2-A-final → M4f | Δ ± SE | Token TB (Δ) | Token p90 (Δ) | M4g (M4f+SUBQ) |
|---|---|---|---|---|---|---|
| **v2 + complex (ít nhiễm)** | 95 | 94 → 95 (+nodoc_035) | **+0,011 ± 0,011** (hòa) | 5980 → 6721 (+12,4%) | 10678 → 12540 (+17,4%) | 95; token TB +18,0% |
| holdout + holdout2 (đã soi) | 66 | 51 → 58 | +0,106 ± 0,038 | 6060 → 6642 (+9,6%) | 9506 → 11314 (+19,0%) | 60; Δ +0,136 ± 0,043 |
| dev4 | 161 | 145 → 153 | +0,050 ± 0,017 | 6014 → 6687 (+11,2%) | 10209 → 12208 (+19,6%) | 155; +0,062 ± 0,019 |

**Đọc kết quả:**
- **Trên tập ít nhiễm, M4f hòa M2-A-final.** Lý do là trần: v2+complex đã đạt 94/95. Trong khi đó token vào vẫn tăng 12% và p90 tăng 17%. Tập này không phân biệt được hai cấu hình, nên mọi bằng chứng ủng hộ M4 đều đến từ 66 câu đã soi.
- **M4f thay đổi ngữ cảnh rất rộng:** 70/99 câu dev-gốc và 59/74 câu ho/h2, kể cả 8/12 câu không có đáp án. Phần lợi chỉ ở 8 câu. Vì vậy rủi ro Perf (LLM trích kém đi, trả lời câu không có đáp án) trải trên khoảng 75% số câu. Đây là lý do bắt buộc phải đo bằng LLM.
- **SUBQ trên dev-gốc:** +333 token/câu (+18% so với M2-A-final) mà không thêm câu nào. Hai câu nó cứu (h2_md_04, h2_md_06) đều là câu đã soi.

## 3. Kịch bản chấm cuối holdout3: `experiments/H2/run_final_h3.py`

**Thiết kế:**
- Chạy code H đã đóng băng của A, 3 cấu hình lấy từ `FROZEN_d4.json` (M2-A-final `e06final`, M4f `e06m4f`, M4g `e06m4g`).
- Mỗi cấu hình 2 mẫu (NONCE 0/1). Sinh câu trả lời bằng `h_core.py` (luna), chấm bằng `judge.py` với `H_JUDGE=gpt-6.1-sol` ép cứng.

**Báo cáo (`runs/final_<set>.json` và bảng in ra):**
- Perf [ĐO], Cost/Time [ƯT].
- **Total gốc** ± SE tuyệt đối.
- **Total-sửa (R1)** so với M2-A-final: chỉ cộng Cost/Time khi ΔPerf ≥ −2SE. Nếu trượt thì dùng Cost/Time của M2-A-final.
- **So cặp (R2)** bằng `protocol.paired`: M4f và M4g so với M2-A-final, và M4g so với M4f. Có ΔPerf ± SE, ΔTotal ± SE và kết luận theo ngưỡng 2SE.
- **Đủ ngữ cảnh (R3)** 0-LLM với cấu hình đóng băng, kèm token TB/p90.
- **Nhãn [ĐO]/[ƯT] (R4)** ghi ngay trong JSON.
- `t_det` đo lại trong cùng tiến trình.
- **Theo nhóm:** từng `category`, cộng nhóm **"văn bản mới"** (câu có văn bản gold không xuất hiện trong gold của dev4). Mỗi nhóm có A, J, Perf/câu, đủ ngữ cảnh và Δ so cặp.
- Mỗi lần chạy ghi lại sha256 của chính script.

**Cách chạy:**

```
cd C:\LegalRAG\experiments\H2 ; ..\C\.venv\Scripts\python.exe run_final_h3.py --check          # hash FROZEN_d4 (không mở dữ liệu)
..\C\.venv\Scripts\python.exe run_final_h3.py --dry-run --set dev      # 0 LLM: in lệnh gen/judge + báo cáo trên run dev cũ
..\C\.venv\Scripts\python.exe run_final_h3.py --run --set holdout3     # chấm thật: check cứng → gen (bỏ qua file đã có) → judge sol → báo cáo
```

**Đã kiểm (0 LLM):**
1. **Dry-run trên dev:**
   - In đúng 6 lệnh gen và 1 lệnh judge.
   - R3 khớp phần 1: 94/95, 95/95, 95/95.
   - Phần báo cáo chạy trên các run dev cũ của debate 3 (ánh xạ qua `--map`) và có in cảnh báo "không phải cấu hình đóng băng".
2. **Kiểm toán học trên run holdout2 cũ** (map: mốc = `e06base`, M2-A-final = `e06final`, +C1 = `e06finalc1`). Kết quả tái lập đúng doc 07:
   - Perf 7,979 / 7,892 / 7,882, khớp 7,98 / 7,89 / 7,88.
   - ΔTotal +0,26 ± 0,08 (07: +0,25 ± 0,08). ΔPerf −0,09 ± 0,16 (07 cũng vậy).
   - Total lệch ≤0,025 so với 07, vì chế độ `--map` không đo lại `t_det`.
3. Có sửa một lỗi trong lúc viết: `HWorld()` phải được dựng sau khi đặt `EMB=06b`. Nếu không, nó dùng mặc định 8b và cho 25/95.

**sha256 đăng ký trước khi mở holdout3:**
- `run_final_h3.py` = `4780fe953024929f37ed080a8f536d02dcceb630323b94abce099efbeeba1f4e`
- `sens_d4.py` = `c51a62629ff4299c7fd3f7bc6fd713309e43e737c30532d1c8914bc5ccae9494`

**Đề nghị luật quyết định (đăng ký trước):**
- Chọn M4f hoặc M4g thay M2-A-final **chỉ khi** trên holdout3 đạt cả hai:
  - (a) R1 đạt;
  - (b) ΔTotal-sửa > 2SE so cặp.
- Nếu M4g hòa M4f (|Δ| ≤ 2SE), chọn **M4f**, vì ít token hơn và ít cơ chế hơn.
- Báo riêng nhóm "văn bản mới". Nếu ΔPerf ở nhóm này < 0, ghi rõ là rủi ro tổng quát hóa.

## 4. Kiểm hash `FROZEN_d4.json`

Đã có (A ghi trong lúc tôi làm). Kiểm hai cách:
- `H/freeze_d4.py --check` báo **FROZEN_d4 OK: 18 file, 3 cấu hình không đổi**.
- `run_final_h3.py --check` (B tự tính lại sha256 file và cfg) báo 0 file đổi, 0 file lõi thiếu hash.

**Đối chiếu số đo 0-LLM:**
- Cấu hình đóng băng của M4f trùng đúng cấu hình tôi đo. M4g = M4f + SUBQ (9000/5).
- `measured_0llm` của A khớp số của tôi: 145 / 153 / 155. Riêng p90 lệch khoảng 30 token do cách lấy percentile (A dùng `t[int(0.9n)]`, tôi dùng nội suy).

**Lưu ý:**
- Bản đóng băng của A có hash cả `H2/ctxsuff.py` và `H2/protocol.py`, nên từ giờ B không được sửa hai file này.
- `run_final_h3.py` và `sens_d4.py` nằm ngoài bản đóng băng của A. Hash của chúng ghi ở mục 3.

## Nguồn
- `docs/research/07_m2_improvement_debate.md` (rubric R1–R4), `docs/research/06_retrieval_methods_scored.md` (nguồn gốc 0,40/0,57).
- `docs/research/debate4/A_round1.md`, `docs/research/debate4/B_round1.md`. Code `experiments/H/{h_core,d4_suff,freeze_d4}.py`.
- SE so cặp: Miller, "Adding Error Bars to Evals", arXiv 2411.00640 — https://arxiv.org/abs/2411.00640
