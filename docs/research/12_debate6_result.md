# 12. Debate 6: Jev (decision model) và kết quả chấm mù holdout6

Ngày 2026-12-02. Có 3 bên, mỗi bên là một agent Opus 5.5 effort high, thảo luận 2 vòng:
- **A:** gate và độ trễ;
- **B:** truy hồi;
- **C:** khâu sinh câu trả lời, kiêm kiểm toán.

Cả 3 bên **CONVERGED**: chỉ đưa đi chấm một ứng viên dùng Jev là **S-J60**, kèm một lượt xác nhận K1 so với base.

- Brief, biên bản và đăng ký trước nằm ở `debate6/`: `BRIEF.md`, `{A,B,C}_round{1,2}.md`, `PREREG_holdout6.md` (§9 và nhật ký chạy).
- Runner đã đóng băng ở `experiments/D6/final/`, `FROZEN_d6.json` có sha256 `0e790585…f5ba`.
- Jev là `typesafe/jev-1.14`, gọi qua OpenRouter Decisions API. LLM sinh câu trả lời là luna, judge là sol, gọi qua codex.
- **[ĐO]** là số đo thật. **[ƯT]** là số tính theo mô hình chi phí/độ trễ của rubric 06; riêng độ trễ của Jev là số đo thật lúc chạy.

## Jev là gì, và vì sao chỉ một hướng sống sót
- Jev là model "quyết định": trả về nhãn kèm xác suất, không sinh văn bản. Giá 0,042 USD cho mỗi 1 triệu token đầu vào.
- Độ trễ đo từ máy local ở VN: p50 0,87 s, p95 1,0 s [ĐO].
- Jev **không tất định**: cùng một đầu vào, xác suất trả về lệch nhau khoảng ±0,03.

Các hướng đã thử trên dev6 (401 câu, đã soi). Perf và AUC là [ĐO], chi phí/độ trễ là [ƯT]:

| Hướng | Số đo | Kết luận |
|---|---|---|
| Jev chọn văn bản cho multi_doc (B) | AUC 0,989, RRF hiện có 0,982 | Lợi ≲ +0,02 Perf, loại |
| Jev chọn Điều (B) | Top-2 trúng 21/31, dense trúng 13/31; nhưng chỉ làm đủ ngữ cảnh thêm 4/19 câu | Gọi trước LLM thì chữ đầu tiên chậm thêm 0,87 s, loại |
| Jev quyết định trả lời hay từ chối (C) | Trần lợi ích nếu quyết định hoàn hảo là +0,18, nhỏ hơn 2SE | Loại |
| Jev phát hiện câu trả lời yếu (A, C) | AUC 0,54–0,65 | Thua mốc 0,68–0,70 của tín hiệu cũ, loại |
| Hiện câu trả lời lượt 2 cho mọi câu (B, đo bằng codex) | +0,16 ± 0,07 Perf trên h4+h5 | 0,0065 USD/câu và chữ đầu tiên chậm thêm ≥ 0,4 s, loại; để dành cho sau v1 |
| **Gate song song S-J60 (A)** | Jev đoán câu cần lượt 2 với AUC 0,857, s1 đạt 0,708 | Ban đầu bị loại vì vượt trần 0,003; **qua được khi người dùng nâng trần lên 0,005** |

**Chẩn đoán quan trọng (C, 0-LLM).** Phần mất điểm lớn nhất, khoảng 0,56 Perf, nằm ở các câu **đã đủ ngữ cảnh**:
- J: 0,285;
- trích sai Khoản: 0,149;
- trích thiếu Điều: 0,095.

Vậy nút thắt hiện nay là khâu sinh câu trả lời và trích dẫn, không phải khâu truy hồi.

## S-J60 hoạt động thế nào
- Jev chạy song song với lượt 1 của K1. Đầu vào là câu hỏi cộng 160 ký tự đầu của mỗi khối ngữ cảnh, khoảng 1.400 token.
- Nếu `miss_en` ≥ 0,6 thì **lượt 2 khởi động ngay**, không chờ lượt 1 trả lời "thiếu ngữ cảnh".
- Câu trả lời cuối vẫn theo đúng luật K1. Prompt lượt 2 chỉ phụ thuộc câu hỏi, nên **câu trả lời giống K1 theo cấu trúc**.
- Lợi ích nằm ở **p95**. Cái giá là tiền cho các lượt 2 chạy thừa.

## Kết quả chấm mù holdout6
Bộ đề có 100 câu: 92 câu có đáp án, 8 câu không. Mỗi cấu hình chạy 2 mẫu. Bộ đề do một agent độc lập viết, verify 100/100 PASS, không trùng 8 bộ cũ.

| | base | **K1** | **S-J60** |
|---|---|---|---|
| Perf [ĐO] | 8,47 | **8,75** | 8,75 (trùng K1 100/100 câu) |
| ΔPerf so với cột trước ± SE | — | **+0,285 ± 0,165** (1,7 SE) | 0 |
| Chấm lại bằng nonce | — | +0,285 (ΣΔJ 15 → 15) | — |
| Câu kém đi | — | 0 | 0 |
| Câu có đáp án bị từ chối nhầm (2 mẫu) | 12 | **4** | 4 |
| Câu không có đáp án bị trả lời nhầm | 0 | 0 | 0 |
| Tỉ lệ chạy lượt 2 | — | 11% | 11% (Jev gắn cờ 26%) |
| USD/câu [ƯT, gồm Jev] | 0,00223 | 0,00261 | 0,00341 (trần 0,005) |
| p50 [ƯT] | 3,79 s | 4,01 s | 3,99 s |
| **p95 [ƯT]** | 4,82 s | 5,91 s | **5,02 s** |
| Δp95 so với K1, CI95 bootstrap | — | — | **−0,89 s [−2,30; −0,17]** |
| Chữ đầu tiên p50 [ƯT] | 2,51 s | 2,59 s | 2,59 s |

- **J theo nhóm, base → K1 [ĐO, chỉ mô tả]:**
  - multi_doc **0,64 → 0,75**
  - table 0,81 → 0,88
  - paraphrase 0,79 → 0,81
  - validity 0,82 → 0,82
  - single 0,88 → 0,86
  - multi_hop 0,90 → 0,86
- **Jev so với lượt 2 thật (mẫu 1):**
  - TPR 9/11, FPR 17/89.
  - 100 lần gọi tốn 0,0059 USD. Độ trễ p50 0,87 s, p95 1,00 s [ĐO].
- **Toàn vẹn:**
  - Ở các câu không chạy lượt 2, K1 trùng base 89/89.
  - S-J60 trùng K1 100/100.
  - Có 2 lỗi Jev ở mẫu 0 (2%), không vượt ngưỡng.

## Quyết định theo luật đã đăng ký trước (PREREG §6)
**(a) K1 so với base: "nhất quán nhưng chưa đủ mạnh".**
- Δ +0,285 nằm trong khoảng dự báo +0,15 đến +0,55.
- Chấm lại không đổi, 0 câu kém đi, từ chối nhầm giảm từ 12 xuống 4.
- Holdout6 có ít câu bị từ chối nhầm hơn holdout5 (12 so với 20), nên R có ít cơ hội cứu hơn.
- **Giữ K1.** Cả hai bộ mù đều cho Δ dương: holdout5 +0,58 (3,1 SE), holdout6 +0,29 (1,7 SE).

**(b) S-J60 so với K1: THẮNG.** Đạt cả 4 điều kiện:
1. Câu trả lời trùng K1 100%.
2. Δp95 = −0,89 s (đạt ngưỡng ≤ −0,5 s), cận trên CI95 là −0,17 (< 0).
3. Qua mọi ràng buộc cứng; chi phí 0,00341 USD/câu, dưới trần 0,005.
4. p50 giảm 0,02 s, chữ đầu tiên không đổi.

Mức giảm p95 nhỏ hơn dự báo (−1,2 đến −2,1 s), vì p95 của K1 trên holdout6 vốn đã thấp (5,9 s).

**Cấu hình query v1 mới: S-J60 = M2-A-final + P2 + R + gate Jev song song (τ = 0,6).** Lựa chọn này theo thứ tự ưu tiên Perf → tốc độ → chi phí: trả thêm khoảng 0,0008 USD/câu để p95 giảm khoảng 0,9 s.

## Hạn chế
- **Chi phí và độ trễ toàn câu là [ƯT].** Độ trễ Jev mới đo từ máy local ở VN, **chưa đo từ Cloudflare Workers**. Cần kiểm ở spike GĐ1: nếu Jev chậm hơn khoảng 2 s thì mất lợi ích p95.
- **Decisions API vẫn đang alpha.** Jev không tất định, và ngưỡng phải hiệu chỉnh lại theo từng phiên bản, nên phải ghim `jev-1.14`. Cần đường fallback về K1 khi Jev lỗi hoặc chậm quá 3 s; runner đã làm vậy.
- **Mẫu nhỏ, nhãn chưa rà chéo.** Mỗi nhóm câu chỉ có 8–20 câu. Ground_truth do một agent viết, chưa có người thứ hai rà.
- **holdout6 đã dùng xong.** Các cải tiến tiếp theo, ví dụ model sinh mạnh hơn cho phần mất 0,56, cần bộ đề mù mới.
