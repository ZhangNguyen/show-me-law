# Đăng ký trước: chấm mù holdout7 (prompt v6)

Điều phối viết ngày 2026-12-02, **trước khi mở `data/eval/holdout7*`**. holdout7 có 100 câu, sha256 `ab836a2b…b5c3`, do một agent độc lập viết, verify 100/100 PASS.

## 1. Cấu hình
Runner: `experiments/D7/prompt/` (bản sao của D6/final, chỉ thêm các phần ghi dưới đây).

| Tên | Định nghĩa |
|---|---|
| **K1** | M2-A-final + P2 + R, dùng prompt v2 và luna low. Đây là đối chứng. |
| **S-J60** | K1 cộng gate Jev song song (τ = 0,6). Là cấu hình v1 hiện tại; câu trả lời trùng K1 theo cấu trúc. |
| **K1P** | K1 nhưng dùng **prompt v6**: chỉ đặt `insufficient` khi không khối nào trả lời được câu hỏi; nếu trả lời được một phần thì trả lời và nói rõ vế nào chưa có căn cứ. Vẫn dùng luna low. |

- Prompt v6 viết một lần, trước khi có bất kỳ kết quả nào: `final_core.py` có sha256 `PROMPT_FROZEN.sha256`. Sau đó chỉ có một thay đổi là thêm `holdout7` vào `BLIND`.
- Hash tại thời điểm đăng ký:

| File | sha256 |
|---|---|
| `final_core.py` | `9e085d48…29cd` |
| `run_final.py` | `9ff970b9…74cc` |
| `score_final.py` | `01de230b…fb5e` |
| `llm.py` | `6ed89087…d195` |
| `D6/common/jev.py` | `99388170…a1cd` |

- **Không chấm K1PS** (gpt-6.2-sol). Lý do: trên holdout5, ΔPerf chỉ +0,02 ± 0,13, trong khi chi phí thật khoảng 0,02 USD/câu, vượt trần 0,005.

## 2. Số liệu đã thấy trước (holdout5, đã dùng, không phải căn cứ quyết định)
- **K1P so với K1:** ΔPerf −0,09 ± 0,14; từ chối nhầm 4 → 0; câu không có đáp án bị trả lời 0 → 2 (h5_un_07); p95 7,25 → 5,24 s; chi phí 0,00288 → 0,00244 USD.

## 3. Quy trình
- Mỗi cấu hình chạy 2 mẫu (luna NONCE 0/1). Judge là sol 6.1, gọi qua codex.
- Chạy tuần tự K1 → S-J60 → K1P, chỉ một tiến trình.
- Trước khi chạy S-J60, số dư OpenRouter phải ≥ 0,040 USD.
- Kiểm toàn vẹn:
  - S-J60 phải trùng K1 100%.
  - Ở các câu không chạy lượt 2 và có cùng prompt, câu trả lời phải trùng nhau. Riêng K1P đổi prompt nên câu trả lời được phép khác.
- Lỗi hạ tầng: chỉ dựng lại từ cache, rồi chấm lại toàn bộ.
- Chấm lại bằng nonce (sol, nonce 7) cho các câu có câu trả lời khác nhau giữa K1 và K1P.

## 4. Luật quyết định (Perf → tốc độ → chi phí)
- **(a) K1P thắng về Perf** nếu ΔPerf(K1P − K1) > 2SE ở cả lượt chấm đầu lẫn lượt chấm lại.
- **(b) Nếu hòa** (|Δ| ≤ 2SE): K1P **thay S-J60** khi thỏa đủ 3 điều kiện:
  1. ΔPerf ≥ −1SE;
  2. tổng số lượt câu không có đáp án bị trả lời (2 mẫu) không vượt K1 quá 2;
  3. p95 của K1P ≤ p95 của S-J60 + 0,3 s.

  Lý do chọn K1P khi hai bên ngang nhau: rẻ hơn, và không phụ thuộc Decisions API bản alpha.
- **(c) Các trường hợp khác:** giữ S-J60.
- Ràng buộc cứng giữ như cũ: ≤ 0,005 USD/câu, p50 ≤ 5 s, p95 ≤ 10 s, chữ đầu tiên ≤ K1 + 0,10 s.

## 5. Dự báo
- K1P − K1: ΔPerf trong khoảng −0,2 đến +0,15.
- Từ chối nhầm giảm mạnh.
- p95 giảm 1–2 s so với K1, gần bằng S-J60.
- Rủi ro chính: câu không có đáp án bị trả lời, nếu model viết "không có quy định" mà không đặt cờ.

## 6. Nhật ký (điều phối, 2026-12-02)
- **Chạy:** `run_h7.sh`, một tiến trình, từ 22:37 đến 23:10, không phải chạy lại lần nào. Số dư OpenRouter trước khi chạy là 0,0464 USD. Jev được gọi 102 lần, tốn 0,0059 USD, có 1 lỗi Jev (chiếm 1%).
- **Toàn vẹn:** S-J60 trùng K1 ở 100% câu (n_changed = 0).
- **Kết quả [ĐO Perf, ƯT tốc độ/chi phí]:**

  | | Perf | ΔPerf so với K1 | p95 | USD/câu |
  |---|---|---|---|---|
  | K1 | 9,071 | – | 6,70 s | 0,00265 |
  | S-J60 | 9,071 | 0 | **5,15 s** (Δ −1,55; CI [−1,96; −0,58]) | 0,00355 |
  | K1P | 8,891 | −0,18 ± 0,11 (−1,7 SE) | 5,86 s | 0,00249 |

- **K1P:**
  - Từ chối nhầm 2 → 0.
  - Câu không có đáp án bị trả lời: 0 → 2 (h7_un_01, h7_un_02), làm U giảm −0,094.
  - Ở câu có trả lời: J trung bình 1,72 → 1,68; tỉ lệ J = 2 từ 0,73 → 0,70.
- **Quyết định theo §4:** Hai bên hòa nhau (|Δ| ≤ 2SE), nhưng K1P **trượt (b)1** vì ΔPerf −1,7 SE, thấp hơn mức −1SE cho phép. K1P cũng **trượt (b)3** vì p95 5,86 s, cao hơn ngưỡng S-J60 + 0,3 = 5,45 s.
  - **Giữ S-J60.**
  - S-J60 lặp lại kết quả thắng về tốc độ trên bộ mù thứ hai: p95 −1,55 s, Perf giữ nguyên.
- Lượt chấm lại bằng nonce không chạy. Lý do: luật chỉ yêu cầu chấm lại để xác nhận một kết luận "thắng", mà ở đây K1P đã trượt ngay ở lượt chấm đầu.
