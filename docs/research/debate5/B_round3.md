# Debate 5 — Bên B, vòng 3: runner chung và đóng băng

Ngày 2026-12-01. Kết luận: **CONVERGED** về K1 = base + P2 + R. K2 = A3 + P2 + R vẫn là ứng viên có điều kiện: A phải đo trên dev5 bằng runner chung và qua ràng buộc cứng (xem §3).

## 1. Runner chung: `C:\LegalRAG\experiments\D5\final\`

| File | Vai trò |
|---|---|
| `final_core.py` | Pipeline của 3 cấu hình trên cùng một World. **base** = M2-A-final (`FROZEN_d4.json`). **K1** = base + P2 + R. **K2** = A3 (`cfg_A3.json`; hàm truy hồi của A chép nguyên văn) + P2 + R. Báo R theo cách refs=expand. Chỉ đọc `experiments/H` |
| `run_final.py` | `run_final.py <set> <base\|K1\|K2> [--samples 2] [--threads ≤3] [--cache-only] [--final]`. Chạy 2 mẫu (NONCE 0/1). **Từ chối `holdout5` nếu thiếu `--final`.** Khi có `--final` thì kiểm lại toàn bộ hash so với `FROZEN_d5.json`, lệch là từ chối. `--cache-only` báo lỗi khi cache trượt, để bảo đảm 0 lời gọi codex |
| `score_final.py` | Judge sol (`H2/judge.py`, lô 6 câu, 3 luồng). Tính Perf so cặp (`H2/protocol.py`). Báo riêng: câu có / không có đáp án; câu có lượt 2 / không; số câu đổi; câu kém đi; ΔTotal; ràng buộc cứng [ƯT] (USD ≤ 0,003, p50 ≤ 5 s, p95 ≤ 10 s, chữ đầu p50 ≤ base + 0,10 s). `--pool` gộp các tập con, mỗi tập chấm riêng. Với holdout5 bắt buộc có `--final` |
| `freeze.py` | Ghi `FROZEN_d5.json`. `--check` kiểm lại hash |
| `check_repro.sh` | Kiểm tái tạo trên dev5 chỉ từ cache |
| `llm.py`, `llm_cache.json`, `qemb_bge_final.npz` | Cache LLM và cache embedding riêng của `final/`, có fsync, `.bak` và ghi nguyên khối (atomic). Khởi tạo bằng bản chép chỉ đọc từ cache của B |

**`FROZEN_d5.json`** (sha256 của file = `2ad3d699…5a76`) gồm:
- sha256 của: 5 file code trong `final/`, `cfg_A3.json`, `H/h_core.py`, `H/vendor/*`, `FROZEN_d4.json`, `H2/judge.py`, `H2/protocol.py`, `H2/rubric.py`, `scripts/eval/score.py` và vector bge-m3;
- cấu hình của 3 phương án (sha `configs_sha256`), model, số mẫu, cách báo R.

Nếu A đổi `cfg_A3.json` thì phải chép bản mới vào `final/` rồi chạy lại `freeze.py`.

## 2. Kiểm tái tạo trên dev5 (0 lời gọi codex mới) [ĐO]
Đã chạy `run_final.py … --cache-only` cho base và K1 trên dev4, holdout3, holdout4, mỗi tập 2 mẫu:
- Không có lời gọi LLM mới. Cache có 4.770 mục trước và sau khi chạy.
- So với lần chạy vòng 2 của B (`B0_*`, `P2RX_*`), 12/12 file **trùng từng bản ghi**: câu trả lời, trích dẫn, cờ từ chối, `retrieved_refs`, danh sách lời gọi.
- `score_final.py dev5 base K1 --pool dev4,holdout3,holdout4`:

| | Perf | ΔPerf ± SE | Câu có / không đáp án | Câu có lượt 2 / không | Câu kém đi | USD/câu | p50 / p95 | Chữ đầu p50 |
|---|---|---|---|---|---|---|---|---|
| base | 8,885 | — | | | | 0,00204 | 3,46 / 4,51 s | 2,492 |
| **K1** | **9,170** | **+0,285 ± 0,085 (tốt hơn)** | +0,285 / 0 | +0,278 / +0,006 | 0 | 0,00242 | 3,58 / 6,56 s | 2,509 (+0,02) |

Perf là [ĐO]; USD và độ trễ là [ƯT]. K1 qua đủ 4 ràng buộc. Kết quả trùng số vòng 2 của B. Lệnh: `bash check_repro.sh`.

`run_final.py holdout5 base` (thiếu `--final`) → `REFUSED: holdout5 is blind…` [ĐO].

## 3. Kiểm trước K2 (0-LLM, dev5) — A cần đo LLM để xác nhận
| | Đủ ngữ cảnh /277 | Token vào lượt 1, TB / trung vị |
|---|---|---|
| base | 247 | 7.140 / 6.693 |
| K2 (A3) | 264 | 8.398 / 7.780 |

- Khớp số 264/277 của A.
- Chữ đầu tăng khoảng **+0,08 s** chỉ riêng ở lượt 1 [ƯT]. Cộng phần của R (khoảng +0,02 s trên dev5) thì **khoảng +0,10 s, đúng sát ngưỡng**.
- USD khoảng 0,0028 trên dev5 [ƯT]. Riêng h3+h4 nặng hơn: A2+P2+R đã là 0,0031.
- Vì vậy K2 rất có thể chỉ qua hoặc trượt sát ngưỡng. Chỉ đưa K2 lên chấm holdout5 nếu `score_final.py dev5 base K2 --pool …` cho `pass_all_hard = true`.

## 4. Lập trường của B
- **CONVERGED: K1 = base + P2 + R là cấu hình chính.**
  - +0,285 ± 0,085 trên dev5, 0 câu kém đi, 0 câu không có đáp án bị lọt, qua mọi ràng buộc.
  - Nguồn lợi là câu bị từ chối. R và P2 không có tham số chỉnh trên câu nào.
- **Rủi ro cần đăng ký trước:**
  - Phần tăng của R nằm hết ở câu chạy lượt 2. Trên dev5, nhóm này trùng với 13 câu đã soi.
  - Trên holdout5, độ lớn phụ thuộc tỉ lệ câu có đáp án bị LLM từ chối, ở dev5 là 4,7%.
  - Đề nghị PREREG báo riêng ΔPerf trên câu có lượt 2 và trên câu không có, kèm tỉ lệ bật lượt 2. `score_final.py` đã báo sẵn hai số này.
- **K2: không bất đồng về luật**, theo đúng điều kiện (a) và (b) của BRIEF. Ý kiến riêng của B: A3 vẫn mang rủi ro "lợi chỉ ở câu đã soi" (101 câu chưa soi −0,02/câu). Thêm vào đó, số đo 0-LLM ở §3 cho thấy K2 sát ngưỡng chữ đầu. B **không** đề nghị nới ngưỡng cho K2.

## 5. Hạn chế
- Judge sol chấm 1 lần. `score_final.py` chưa có chấm lại bằng nonce. Nếu PREREG của C yêu cầu 2 lần chấm thì cần thêm tùy chọn này *trước* khi đóng băng, rồi chạy lại `freeze.py`.
- Cost và độ trễ là [ƯT] theo rubric 06. Ngưỡng tuyệt đối 2,5 s sẽ được kiểm ở spike Cloudflare.
- Codex hết quota tới 20:47, nên vòng 3 chưa chạy LLM mới nào.
