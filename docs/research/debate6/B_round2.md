# Debate 6, vòng 2, bên B: runner D6/final, xét lại các hướng truy hồi theo trần mới, bảng "lượt 2 bắt buộc"

Ngày 2026-12-02. Thứ tự ưu tiên theo BRIEF đã sửa: Perf, rồi tốc độ, rồi chi phí. Trần 0,005 USD/câu, đã tính Jev.
[ĐO] là đo thật, [ƯT] là theo mô hình rubric 06 hoặc `a_model`. **Chi Jev vòng 2 của B: 0 USD.** Tổng B vẫn là 0,00706 / 0,015.
Codex (0 USD) dùng cho bảng F2 ở §3: 294 lời gọi sinh lượt 2 cộng lượt chấm sol.

## Kết luận
- **CONVERGED với A và C:** đóng băng **một** ứng viên Jev là **S-J60** (gate song song của A). Ngoài ra chạy xác nhận **K1 so với base**.
- B không đề xuất thêm ứng viên truy hồi nào. Lý do:
  - cờ chọn Điều (E2) và cờ chọn văn bản (E1) không làm S-J60 nhanh thêm;
  - "giữ lượt 2 cho câu được gắn cờ" không có lợi Perf (§3).
- Runner `experiments/D6/final/` đã xong: chạy được base / K1 / S-J60, từ chối holdout6 nếu thiếu `--final`, có `FROZEN_d6.json`. Đã kiểm tái tạo trên holdout5 chỉ từ cache.

## 1. Runner `experiments/D6/final/` [ĐO]
- **Nguồn:** sao từ `D6/B/k1/`, tức `D5/final` cộng retry khi `os.replace` bị Windows khóa. Bản này đã tái tạo K1 khớp 8/8 file ở vòng 1.
- **Cấu hình:** `CONFIGS` gồm base, K1, K2 (giữ cho tương thích) và **S-J60**.
- **Tập đề:** `holdout6_blind.jsonl` chỉ được đăng ký trong `enable_blind()`. `run_final.py` và `score_final.py` từ chối holdout6 nếu không có `--final` (đã thử: "REFUSED"). Với `--final`, runner kiểm `freeze.verify()` trước khi nạp đề.
  - B **chưa** chạy `--final` và chưa mở file holdout6.
- **S-J60** (đặc tả trong `A_round2.md` §2). Phần state, câu hỏi và `body()` chép nguyên từ `D6/A/a_jev.py`:
  - Câu trả lời giữ đúng như K1: cùng prompt, cùng luật R + P2, nên ΔPerf = 0 theo cách dựng.
  - Mỗi bản ghi có thêm các trường `jev_miss_en`, `jev_lat_s`, `jev_tok`, `jev_cached`, `jev_error`, `spec`, `spec_p2_in_chars`.
  - `spec` đúng khi `miss_en` ≥ 0,6 và prompt lượt 2 khác lượt 1.
  - Jev lỗi, timeout > 3 s hoặc refusal: không gắn cờ, đi đường K1.
  - Jev dùng cache và ledger riêng: `D6/final/jev_cache.json`, `jev_ledger.jsonl`, trần 0,012 USD. Mẫu 2 trúng cache của mẫu 1, nên mỗi câu chỉ gọi Jev **một lần** (A đã đo Jev không tất định).
- **`score_final.py`:**
  - Mô hình chi phí và độ trễ cho bản ghi S-J60 chép logic `a_model.simulate(mode="spec")`:
    - tính tiền Jev cho mọi câu có gọi LLM;
    - lượt 2 bắt đầu ở T0 + độ trễ Jev;
    - lượt 2 thừa tính theo **từng mẫu**, out bằng trung vị gen2 của file.
  - Trần đổi sang **USD ≤ 0,005**.
  - Báo thêm `dp95`, CI 95% bootstrap ghép cặp theo câu (2000 lần, seed 0), `n_spec`, `jev_errors`.
- **Kiểm tái tạo** (`check_repro.sh`, holdout5, chỉ từ cache: 0 codex, 0 USD Jev, Jev lấy từ bản sao cache của A):

| Kiểm | Kết quả |
|---|---|
| base so với K1 | Perf 8,152 → 8,732, **ΔPerf +0,581 ± 0,186**, khớp báo cáo 11 |
| K1 so với S-J60 | ΔPerf 0,000, 0 câu đổi |
| State Jev của runner so với A | **46/46** câu holdout5 A từng gọi đều trúng cache, `miss_en` trùng 100%; 51 câu A chưa gọi thì ghi "cache miss" (= không cờ) |
| Mô hình ràng buộc runner so với `a_model.simulate` (cùng cờ) | Trùng: 0,00327 USD, p50 3,846 s, p95 5,215 s, chữ đầu 2,575 s [ƯT]. Δp95 −2,03 s, CI [−2,63; −1,13] (chỉ là kiểm cơ chế: 51 câu chưa có Jev; số đầy đủ của A là 0,00394 USD) |

- `FROZEN_d6.json`: 20 file (runner, `common/jev.py`, h_core, vendor, judge/protocol/rubric/score, vectors) và mọi trường của `CONFIGS`, kể cả tham số Jev. `freeze.py --check` báo OK.
- Lệnh holdout6 (sau khi PREREG của C chốt):
  - `run_final.py holdout6 base --final`;
  - rồi `K1 --final`;
  - rồi `S-J60 --final`: S-J60 dùng lại cache LLM của K1, chỉ gọi Jev;
  - rồi `score_final.py holdout6 base K1 --final` và `score_final.py holdout6 K1 S-J60 --final`.

## 2. Xét lại hai hướng của B theo trần 0,005 [Jev ĐO từ vòng 1, độ trễ ƯT]
**a) Kích lượt 2 sớm khi Jev thấy thiếu Điều (E2).**
- A đo trên đúng các câu trả lời Jev B đã lưu: với nhãn "K1 chạy lượt 2", cờ E2 bắt 1/7 câu, báo nhầm 6/42, và không bắt thêm câu nào mà `miss_en` bỏ sót.
- B đồng ý: **không gộp**. Gộp vào thì thêm khoảng 1.500 token cho mỗi request.

**b) Thêm văn bản có p > 0,7 (E1) như một cờ OR với S-J60.**
- Trên 25 câu multi_doc có cả E1 và Jev của A:
  - E1 bắt thêm 2 câu chạy lượt 2 mà A bỏ sót (h4_md_11, h5_md_12);
  - E1 báo nhầm 0/13 câu không chạy lượt 2.
- Nhưng mô phỏng h4+h5 bằng `a_model`: p95 5,292 → **5,292 s** (không đổi), USD không đổi. Hai câu này không nằm ở đuôi p95.
- Chưa đo FPR ở các loại câu khác, mà E1 thêm khoảng 1.000 token Jev mỗi câu. **Loại.**

## 3. Bảng F2: "lượt 2 bắt buộc cho mọi câu" (Perf nếu giữ lượt 2 cho câu được gắn cờ) [ĐO, codex]
Ý tưởng (A §5 và B vòng 1): S-J60 đã trả tiền cho lượt 2 đầu cơ. Nếu dùng câu trả lời lượt 2 khi nó được giữ (luật K1: g2 nếu keep, không thì g1), có thể tăng Perf ở các câu "trả lời thiếu mà không từ chối".
- Cấu hình F2 trong `D6/B/k1` (chỉ thí nghiệm, không có trong runner final): mọi câu qua cổng đều chạy lượt 2 với ngữ cảnh R. Chạy holdout4 + holdout5, 2 mẫu, judge sol.
- Δ_q = Perf(F2) − Perf(K1) theo từng câu. Từ đó suy ra mọi luật "đổi sang lượt 2 khi gắn cờ" mà không cần gọi LLM thêm.

**Kết quả (h4+h5, 180 câu: 166 có đáp án, 14 không; 144 câu có lượt 2 mới):**

| Luật | ΔPerf so với K1 | Ghi chú |
|---|---|---|
| Luôn đổi (F2 cho mọi câu) | **+0,163 ± 0,071** [ĐO] (h4 +0,14 ± 0,11; h5 +0,18 ± 0,09) | 31 câu tốt lên, 26 câu kém đi, 0 câu không có đáp án bị lọt |
| Oracle (chỉ đổi khi có lợi) | +0,284 [ĐO, trần] | — |
| S-J60 + đổi, τ = 0,6 | +0,095 ± khoảng 0,06 [ƯT: Δ ĐO, ngoại suy trọng số mẫu âm của A] | 37/88 câu trong mẫu được gắn cờ |
| S-J60 + đổi, τ = 0,5 | +0,127 ± khoảng 0,07 [ƯT] | 50/88 |
| S-J60 + đổi, τ = 0,7 / 0,8 | +0,049 / +0,029 [ƯT] | — |

**Ràng buộc [ƯT] (mô phỏng kiểu `a_model`, câu đổi hiện lượt 2 nên chữ đầu = T0 + độ trễ Jev + prefill lượt 2):**
- **Luôn đổi:** khoảng 0,0065 USD/câu (A: "luôn chạy lượt 2 song song" là 0,00647), **vượt trần 0,005**. Chữ đầu p50 tăng khoảng 0,4 s trở lên, vì prefill lượt 2 khoảng 13k token. **Loại.**
- **S-J60 + đổi, τ = 0,6** (trên mẫu 88 câu, giàu câu trig): chữ đầu p50 2,73 → **2,93 s (+0,20 s)**, vượt trần +0,10.
  - Trên toàn tập, tỉ lệ câu được gắn cờ thấp hơn (khoảng 34% so với 42% trong mẫu), nhưng vẫn dễ vượt.
  - ΔPerf < 2SE.
  - **Loại.**
- τ = 0,7–0,8: chữ đầu tăng khoảng +0,02–0,06 s, nhưng ΔPerf chỉ +0,03–0,05, không phân biệt được với 0. **Loại.**

**Đọc kết quả:**
- Ngữ cảnh lượt 2 (K20 + mở rộng theo vế) cho câu trả lời **tốt hơn trung bình** ngay cả khi lượt 1 không từ chối: +0,16 ± 0,07 trên h4+h5, khoảng 2,3 SE. Đây là bằng chứng rằng ngữ cảnh lượt 1 của K1 còn hẹp.
- Nhưng muốn dùng nó cho mọi câu thì phải trả giá về chi phí hoặc chữ đầu, vượt ràng buộc hiện tại.
- **Ghi lại cho sau v1:** nếu ràng buộc chữ đầu được nới, hoặc model sinh có prefill nhanh hơn, thì "ngữ cảnh R cho mọi câu" (bỏ lượt 1, khoảng 0,0037 USD/câu [ƯT]) là ứng viên Perf đáng chấm mù. Lưu ý:
  - h4+h5 đã soi, nên cần bộ mới;
  - ở đây chỉ có 1 cấu hình, không chỉnh theo test.

## 4. Báo theo yêu cầu BRIEF
- **Biến thể đã thử ở vòng 2:**
  - cờ E1 OR S-J60 (1);
  - gộp E2 (đo lại bởi A, B đồng ý);
  - F2: 1 cấu hình, với các luật đổi suy ra (luôn đổi / oracle / theo cờ Jev).
- Bước cắt token ngữ cảnh lượt 1 bị dừng theo yêu cầu điều phối khi trần nâng lên 0,005. Script nháp `D6/B/ctxcut.py` chưa cho số nào.
- Có đáp án / không có đáp án và đã soi / chưa soi: xem §3. Toàn bộ dev6 đã soi.

## File
- `experiments/D6/final/`: `final_core.py`, `run_final.py`, `score_final.py`, `freeze.py`, `FROZEN_d6.json`, `check_repro.sh`, `runs_check/`
- `experiments/D6/B/k1/runs/F2_*`, `experiments/D6/B/f2_table.py`, `f2_table.json`
