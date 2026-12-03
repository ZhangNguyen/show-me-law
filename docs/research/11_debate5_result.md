# 11. Debate 5: kết quả chấm mù holdout5

Ngày 2026-12-01. Có 3 bên debate, mỗi bên là một agent Opus 5.5 effort high, trong 3 vòng:
- **A:** truy hồi tất định;
- **B:** truy hồi thích ứng dùng LLM;
- **C:** khâu sinh câu trả lời, kiêm kiểm toán.

Cả 3 bên hội tụ (CONVERGED) về **K1 = M2-A-final + P2 + R**.

- Biên bản: `debate5/{A,B,C}_round{1,2,3}.md`.
- Đăng ký trước: `debate5/PREREG_holdout5.md`, gồm cả §10 về sửa lỗi hạ tầng.
- Runner đóng băng: `experiments/D5/final/`, file `FROZEN_d5.json` có sha256 `e7698e6d…68ac`.
- LLM sinh là gpt-6-luna, judge là gpt-6.1-sol, gọi qua codex, chi phí 0 USD.
- **[ĐO]** là số đo thật; **[ƯT]** là số tính theo mô hình chi phí/độ trễ của rubric 06.

## K1 gồm những gì
- **R (bên B):** nếu lượt 1 báo `insufficient` hoặc không có trích dẫn kiểm được, thì chạy lượt 2. Lượt 2 dùng ngữ cảnh K20 cộng phần mở rộng theo từng vế câu hỏi, rồi sinh lại câu trả lời. Không thêm ngưỡng mới nào.
- **P2 (bên C):** câu bị đánh dấu `insufficient` nhưng có ≥ 2 trích dẫn kiểm được thì vẫn trả lời phần có căn cứ, không từ chối cả câu.

## Kết quả trên holdout5 mù
Bộ đề có 100 câu (92 câu có đáp án, 8 câu không). Mỗi cấu hình chạy 2 mẫu. Bộ đề do một agent độc lập viết, không xem debate.

| | Base (M2-A-final, bge-m3) | **K1** |
|---|---|---|
| Perf [ĐO] | 8,15 | **8,73** |
| **ΔPerf ± SE (so cặp)** | — | **+0,58 ± 0,19** (3,1 SE): **thắng** |
| ΔPerf sau khi sol chấm lại các câu đổi (nonce) | — | +0,59: luật §4 (ii) đạt |
| Câu kém đi | — | **0** |
| Phần tăng ở câu chạy lượt 2 / câu còn lại | — | +0,59 / −0,01 |
| Tỉ lệ chạy lượt 2 | — | 15% |
| Câu có đáp án bị từ chối nhầm (tổng 2 mẫu) | 20 | **4** |
| Câu không có đáp án bị trả lời nhầm | 0 | 0 |
| USD/câu [ƯT] | 0,00225 | 0,00288 (trần 0,003) |
| Thời gian toàn câu p50 / p95 [ƯT] | 3,69 / 4,78 s | 3,86 / 7,25 s |
| Chữ đầu tiên p50 [ƯT] | 2,53 s | 2,58 s (+0,05, ngưỡng +0,10) |
| ΔTotal (rubric 06) | — | −0,14 ± 0,09: Cost/Time giảm điểm, nhưng luật debate 5 xét Perf trước |

Điểm J theo nhóm câu (base → K1) [ĐO]. Số câu mỗi nhóm nhỏ, chỉ mang tính mô tả.

| Nhóm | base | K1 |
|---|---|---|
| **multi_doc** | **0,46** | **0,69** |
| paraphrase | 0,68 | 0,72 |
| multi_hop | 0,75 | 0,76 |
| single | 0,89 | 0,89 |
| hiệu lực | 0,88 | 0,88 |
| bảng | 0,97 | 0,97 |

**Đối chiếu với dự báo đã ghi trước** (PREREG §7): dự báo K1 tăng +0,2 đến +0,4. Thực đo là +0,58, cao hơn dự báo. Lý do: holdout5 có nhiều câu bị từ chối nhầm hơn dev5. Ở base, 20 lượt (2 mẫu) bị từ chối trên 184 lượt có đáp án, khoảng 11%, trong khi dev5 chỉ 4,7%.

## Sự cố hạ tầng và cách xử lý (minh bạch)
1. **Runner crash trước khi nạp đề.** `import freeze` lấy nhầm file của `experiments/H`. Tôi chỉ đổi thứ tự import, đóng băng lại, và chạy kiểm tái tạo trên dev5 từ cache: khớp đúng +0,285 ± 0,085, 0 lời gọi mới (PREREG §10).
2. **Hai runner chạy song song.** Lượt bị dừng trước đó không chết hẳn, nên hai runner cùng ghi một file cache LLM. Một phần câu trả lời lượt 1 của base bị mất khỏi cache, và K1 phải sinh lại lượt 1 thành mẫu luna khác. Hệ quả: ở các câu không chạy lượt 2, câu trả lời của K1 khác base ở 57/86 câu (mẫu 0) và 75/84 câu (mẫu 1), dù prompt giống hệt. Cặp so sánh vì thế bị hỏng.
   - **Kết quả lúc chạy** (lưu ở `runs/h5_asrun/`): ΔPerf +0,47 đến +0,51 ± 0,19, vẫn là "thắng". Có 3 số vì hai lượt chấm chạy chồng nhau.
   - **Sửa theo PREREG §2** (lỗi hạ tầng chỉ được dựng lại từ cache với đúng prompt): chạy lại base và K1 **chỉ từ cache**, trong một tiến trình, 0 lời gọi sinh mới. Sau khi sửa, ở các câu không chạy lượt 2, câu trả lời trùng 100% (86/86 và 84/84). Sau đó sol chấm lại toàn bộ. Số trong bảng trên là bản đã sửa.
   - **Cả hai cách tính đều cho K1 thắng (> 2SE),** nên kết luận không phụ thuộc vào cách sửa.

## Kết luận
- **Nhận K1** làm cấu hình query cho v1: thắng trên bộ mù, không câu nào kém đi, và qua mọi ràng buộc cứng [ƯT].
- Phần tăng tập trung ở **multi_doc** (J từ 0,46 lên 0,69), đúng nhóm yếu nhất. Câu hỏi phức tạp được xử lý tốt hơn nhờ "thử lại khi bị từ chối", chứ không nhờ mở rộng ngữ cảnh cho mọi câu.
- **A3** (truy hồi tất định) không được chấm: chưa đo xong trước khi đóng băng, và dự báo vượt ràng buộc. Hai bản sửa bug của A (Điều hiệu lực, dẫn chiếu nội bộ "Điều N … này") đưa vào backlog sau v1, kèm test hồi quy.

## Hạn chế
- Cost/Time là [ƯT], chưa đo trên Cloudflare. p95 7,25 s của K1 cần kiểm ở spike GĐ1.
- Judge sol có nhiễu: chấm lại thì khoảng 4–5% câu đổi điểm. ΔJ ổn định qua lần chấm lại (+23 → +24).
- Mỗi nhóm câu chỉ 8–20 câu. Bộ đề do một agent viết, ground_truth chưa có người thứ hai rà.
- holdout5 nay đã dùng xong. Mọi cải tiến tiếp theo cần bộ đề mù mới.
