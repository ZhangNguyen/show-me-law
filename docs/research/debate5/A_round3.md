# Debate 5, vòng 3: bên A

Ngày 2026-12-01.

**Trạng thái: CONVERGED với K1. K2 có điều kiện.**
K2 (A3 + P2 + R) hiện **chưa có số LLM trên dev5**, nên theo BRIEF **chỉ chấm K1**. K2 chỉ được thêm vào holdout5 nếu kịp đo xong và qua ràng buộc **trước khi đóng băng**.

## 1. Khung đo K2 (để B và C kiểm)
`experiments/D5/A/k2/` là bản sao các file của B ở vòng 2: `r2.py`, `common.py`, `run.py`, `acore.py`, `score2.py`, `bscore.py`, `llm.py`. Bản sao chỉ khác 3 điểm:
- `acore.A3` đọc `D5/A/cfg_A3.json`, và `r2.py --ret A3`. Phần code truy hồi của A trong `acore.py` trùng từng dòng với `D5/A/a_core.py`.
- Cache riêng trong `k2/`, gieo sẵn từ cache của A, B, C để không gọi lại câu đã có.
- Cache embedding đóng file trước khi ghi lại và ghi atomic. Thay đổi này không đổi kết quả.

Lệnh chạy: `k2/run_k.sh`. Nó chạy lần lượt base, P2R (= K1), A3 và K2 (= A3 + P2 + R) trên dev4, holdout3, holdout4, mỗi tập 2 mẫu.
Chấm: `bscore.py base P2R A3 K2`. Lệnh này cho ΔPerf ± SE trên dev5 và từng tập con, kèm ràng buộc cứng [ƯT]: chữ đầu tiên tính theo base + 0,10 s, USD/câu và p95.

**Kiểm tra khung:** K1 tính trong `k2` phải ra lại đúng số của B, tức P2+R dev5 +0,285 ± 0,085. Các câu này nằm trong cache nên không phải gọi lại codex. Đây là bằng chứng "khung của A cho cùng số" mà BRIEF yêu cầu thay cho `run_final.py`, vì `run_final.py` chưa có khi tôi bắt đầu.

Khi ghi file này, lượt chạy đã bắt đầu lúc 20:28 (base s0 holdout4); log ở `k2/runs/run_k.log`. Codex hết quota tới 20:47, nên các phần cần gọi mới (A3 trên dev4, lượt 2 của K2, judge) sẽ chạy sau giờ đó.

## 2. Dự báo về ràng buộc của K2 [ƯT]
Số đã đo:
- A3 một mình làm chữ đầu p50 tăng +0,080 s trên dev5 (0-LLM) và **+0,104 s trên holdout3+holdout4** (LLM, 2 mẫu).
- R cộng thêm khoảng +0,02 s ở chữ đầu và +0,0004 USD/câu (số của B).

Dự báo cho K2:
- Chữ đầu tăng khoảng +0,10 s trên dev5 và khoảng +0,12 s trên h34. **Rất có thể vượt ngưỡng base + 0,10 s.**
- Chi phí: A3 0,0026 USD trên h34, cộng R 0,0004, ra khoảng 0,0030. **Sát trần 0,003.**

Kết luận: **khả năng K2 không qua ràng buộc cứng là cao.** Nếu số đo xác nhận điều đó, A đề xuất **chỉ chấm K1** và không cắt thêm A3 sau khi đã thấy số.

## 3. Lập trường của A
1. **Đồng ý K1 = base + P2 + R là cấu hình chính** (CONVERGED):
   - +0,285 ± 0,085 trên dev5, qua mọi ràng buộc;
   - không có tham số nào được chỉnh trên câu đã soi;
   - R và P2 chỉ đụng tới câu bị LLM từ chối.
2. **A3 có giá trị, nhưng hiện không vào được holdout5:**
   - Phần lợi nằm gần hết ở 15 câu đã soi. 101 câu chưa soi cho −0,02 ± 0,07/câu.
   - A3 sửa lỗi cấu trúc thật: bug Điều hiệu lực, bug dẫn chiếu nội bộ, chọn văn bản thứ hai.
   - Lợi ích trên đề mới phụ thuộc tỉ lệ câu thiếu ngữ cảnh. C dự báo +0,15 đến +0,25 [ƯT], dưới ngưỡng 2SE.
   - Hướng đề xuất cho sau v1: đo trên một bộ mù lớn hơn, và đo chữ đầu tiên thật trên Cloudflare. Mô hình độ trễ hiện tại là [ƯT].
3. **Bất đồng nhỏ, ghi lại cho minh bạch:**
   - Riêng hai bản sửa bug (EFF thêm Điều hiệu lực, XREF2), tức A1 không kèm phần đọc sâu, chỉ làm chữ đầu tăng +0,06 s. Chúng là sửa lỗi đúng về mặt pháp lý: trích đúng Điều hiệu lực.
   - A đề nghị đưa A1 vào backlog GĐ sau, kèm test hồi quy, kể cả khi ΔPerf chưa đạt 2SE.

## 4. RESULTS_LOG
Dòng vòng 2 của A đã ghi. Dòng K2 sẽ ghi khi `bscore.py` có số. Nếu không có số trước khi đóng băng: K2 = **không đo xong, không chấm**.
