# Debate 5, bên C, vòng 3

Ngày 2026-12-01. **Trạng thái: CONVERGED với K1 = base + P2 + R.** K2 = A3 + P2 + R chỉ vào holdout5 nếu A có số LLM 2 mẫu trên dev5 và qua ràng buộc trước khi đóng băng. Lúc viết file này A chưa có số, nên **holdout5 chỉ chấm BASE và K1**.

## 1. Đăng ký trước
- Đã viết `docs/research/debate5/PREREG_holdout5.md`, gồm:
  - cấu hình BASE / K1 / K2 kèm định nghĩa chính xác của P2 và R, khớp `final_core.py`;
  - hash lấy từ `FROZEN_d5.json` (sha256 `2ad3d699…5a76`);
  - 2 mẫu luna, judge sol;
  - **dùng lại J của BASE cho câu trả lời trùng** (đề xuất của A);
  - 1 lần chấm lại sol độc lập trên các câu đổi;
  - luật thắng: ΔPerf > 2SE, chấm lại cho Δ > 0, qua ràng buộc; nếu K1 và K2 hòa thì chọn K1;
  - báo riêng câu có / không có đáp án, câu có / không chạy lượt 2, số câu kém đi;
  - ràng buộc [ƯT] với chữ đầu ≤ base + 0,10 s;
  - dự báo ghi trước.
- **Còn mở, điều phối cần quyết trước khi ký:**
  - `score_final.py` hiện chấm **toàn file**, chưa có (a) dùng lại J của BASE và (b) lần chấm lại nonce.
  - Ảnh hưởng của (a) đo trên dev5 là ≤ +0,006 Perf (B, `dPerf_unchanged`).
  - Hai lựa chọn:
    - B thêm (a) và (b) vào `score_final.py`, rồi tạo lại `FROZEN_d5.json`. C sẽ chạy lại `verify_final.py`.
    - Giữ nguyên code, dùng phương án thay thế đã ghi ở §2 của PREREG: chấm toàn file, báo riêng Δ ở câu không đổi, chấm lại bằng `D5/C/rejudge.py`.

## 2. Kiểm runner đóng băng trên dev5 [ĐO]
Script: `experiments/D5/C/verify_final.py`. Phép kiểm so từng bản ghi của runner với bản ghi vòng 2 của B (`B0`, `P2RX`), rồi tính Perf bằng `H2/protocol.py`.

| Phép kiểm | Bản ghi trùng (answer, cited_refs, abstain, retrieved_refs, pass2) | Perf BASE / K1 | ΔPerf ± SE | Kết luận |
|---|---|---|---|---|
| File chạy của B trong `final/runs` | 12/12 tổ hợp, 100% câu; judge trùng 100% | 8,885 / 9,170 | +0,285 ± 0,085 | **REPRODUCED** |
| C tự chạy lại `run_final.py --cache-only` trên bản sao code cùng sha256 (`D5/C/final_check/`), 0 lời gọi codex | 12/12, 100% | 8,885 / 9,170 | +0,285 ± 0,085 | **REPRODUCED** |

- `freeze.py --check` trả về OK.
- Chỉ `dCostTime` lệch 0,002, vì `t_det` được đo lại trên máy. Đây là [ƯT], không ảnh hưởng Perf.
- **Chưa kiểm bằng chạy thật** việc runner từ chối `holdout5` khi không có `--final`: lệnh bị hệ thống quyền chặn. Chỉ kiểm bằng đọc code: `run_final.py` thoát trước khi nạp tập nếu `set == "holdout5"` mà không có `--final`, và với `--final` thì gọi `freeze.verify()`.

## 3. Lập trường cuối của C
1. **K1 = base + P2 + R** là cấu hình chính. Lý do [ĐO, dev5]:
   - +0,285 ± 0,085;
   - 0 câu không có đáp án bị lọt;
   - qua ràng buộc [ƯT]: chữ đầu +0,02 s, 0,0024 USD/câu, p95 6,56 s;
   - không có ngưỡng mới, trừ "≥ 2 trích dẫn" của P2.
2. **K2:** đồng ý với A rằng không cắt thêm A3 sau khi đã thấy số. Không có số thì không chấm.
3. **Kỳ vọng thực tế:**
   - Ngưỡng 2SE trên holdout5 khoảng 0,25–0,3, nên K1 có khả năng đáng kể cho "hòa" dù Δ dương.
   - Luật đã đăng ký trước: hòa thì giữ BASE.
   - C không đề xuất ngoại lệ nào.
4. **Bất đồng còn lại:** không có về cấu hình. Chỉ còn việc kỹ thuật ở §1 (judge dùng lại / chấm lại trong `score_final.py`), chờ điều phối chọn.

## 4. File
- `experiments/D5/C/verify_final.py`: kiểm tái tạo; biến môi trường `FR` chọn thư mục chạy cần kiểm.
- `experiments/D5/C/final_check/`: bản sao runner và kết quả chạy lại của C.
- `docs/research/debate5/PREREG_holdout5.md`.
