# 10. Câu hỏi phức tạp: nhận diện, truy vấn nhiều lần, từ đồng nghĩa

Ngày đo: 2026-12-01. Embedding: bge-m3 (lựa chọn production, xem 09). Tham số: M2-A-final (`FROZEN_d4.json`).
LLM sinh: gpt-6-luna; giám khảo: gpt-6.1-sol, cả hai gọi qua codex, chi phí 0 USD.

- Code: `experiments/H/runs/complex/`, gồm `diag.py` (0 LLM), `adaptive.py`, `ctx_ad.py`, `analyze.py`, `score_h4.py`.
- Đăng ký trước khi mở holdout4: `PREREG_holdout4.md` (có sha256 của code).
- Bộ đề mù mới: `data/eval/holdout4_blind.jsonl`, 80 câu (74 có đáp án, 6 không có đáp án). Một agent độc lập viết bộ đề và không xem code pipeline (xem `README_holdout4.md`).
- Phân bố: single 14, paraphrase 16 (đều có `synonym_pairs`), multi_hop 16, multi_doc 16, bảng 6, hiệu lực 6, không có đáp án 6.
- Nhãn: **[ĐO]** là số đo thật; **[ƯT]** là số tính theo mô hình chi phí/độ trễ của rubric 06.

## Ba câu hỏi và câu trả lời

### 1. Nhận diện câu phức tạp trước khi gọi LLM: được, nhưng không dùng được để quyết định
Mỗi tín hiệu dưới đây đều tính được gần như không tốn gì. AUC đo trên dev4 (161 câu) và holdout4 (74 câu). **[ĐO]**

| Tín hiệu | AUC đoán "câu phức tạp" (dev4 / h4) | AUC đoán "ngữ cảnh thiếu" (dev4 / h4) |
|---|---|---|
| Độ dài câu hỏi (số từ) | **0,88 / 0,86** | 0,68 / 0,70 |
| Số vế hỏi (`subquestions`) | 0,74 / 0,74 | 0,68 / 0,64 |
| Khoảng cách điểm văn bản top-1 và top-2 | 0,66 / 0,70 | 0,55 / 0,63 |
| Biên điểm Điều top-1 và top-5 | 0,63 / 0,62 | 0,58 / 0,69 |
| s1 (điểm dense cao nhất) | 0,48 / 0,43 | 0,53 / 0,37 |
| Từ nối ("đồng thời", "nếu… thì"…) | 0,55 / 0,52 | 0,52 / 0,43 |

- Nhận ra **loại** câu phức tạp khá dễ. Riêng độ dài câu hỏi đã đạt AUC 0,86–0,88.
- Biết trước câu nào **sẽ thiếu ngữ cảnh** thì khó: AUC chỉ 0,6–0,7. Nhiều câu phức tạp vẫn được lấy đủ ngữ cảnh: dev4 có 9/34 câu thiếu, holdout4 có 9/32 câu thiếu. Ngược lại, có câu đơn giản vẫn thiếu.
- Hệ quả: dùng "câu phức tạp" làm cờ để mở rộng truy vấn sẽ tốn token cho nhiều câu không cần.
  - Ví dụ trên holdout4: luật "≥2 vế thì lấy K20" bật cho 53/74 câu, đạt 68/74 đủ ngữ cảnh nhưng ở 14,1k token. Base chỉ dùng 7,9k token cho 62/74.

### 2. Biết khi nào cần truy vấn nhiều lần: để LLM tự khai (M2-AD), kết quả hòa
Thiết kế M2-AD:
- Lượt 1 giống base, prompt chỉ thêm trường `need`: tối đa 2 truy vấn bằng thuật ngữ pháp lý cho phần còn thiếu.
- Nếu `need` không rỗng, hoặc LLM báo thiếu, hoặc không có trích dẫn hợp lệ: mỗi truy vấn trong `need` được xếp hạng hybrid, thêm văn bản và Điều mới (≤9.000 ký tự), rồi sinh lại câu trả lời.

| holdout4, 2 mẫu | base | M2-AD |
|---|---|---|
| Đủ ngữ cảnh [ĐO] | 62/74 | 64–65/74 |
| Tỉ lệ chạy lượt 2 [ĐO] | 0 | 9–10/80 (bắt được 6–7 trên 12 câu thiếu ngữ cảnh) |
| Perf [ĐO] | 8,43 | 8,47 (ΔPerf +0,05 ± 0,13, **hòa**) |
| Token vào / câu [ĐO] | 7,8k | 8,9k |
| USD/câu [ƯT] | 0,00226 | 0,00257 |
| Time [ƯT] | 7,93 | 7,05 |
| **Total** | **8,11** | 7,82 (ΔTotal −0,29 ± 0,07, **kém hơn**) |

J theo nhóm (base → M2-AD) [ĐO]. Mỗi nhóm n nhỏ, chỉ mang tính mô tả:

| Nhóm | base | M2-AD |
|---|---|---|
| multi_doc | 0,70 | **0,81** |
| multi_hop | 0,81 | 0,77 |
| paraphrase | 0,75 | 0,69 |
| single | 0,91 | 0,89 |
| hiệu lực | 0,79 | 0,88 |
| bảng | 1,00 | 1,00 |

Trên dev4 [ĐO]: lượt 2 chạy ở 10/173 câu; đủ ngữ cảnh tăng từ 146 lên 148/161.

**Kết luận theo luật đã đăng ký trước: không nhận M2-AD, giữ base.**
- M2-AD giúp multi_doc, vì truy vấn trong `need` gọi đúng tên văn bản thứ hai.
- Nhưng trường `need` làm **mọi** câu trả lời dài hơn, và lượt 2 kéo dài p90. Vì vậy Time và Cost giảm nhiều hơn phần Perf tăng.

### 3. Từ đồng nghĩa và diễn đạt khác: không phải nút thắt chính
- Đo độ trùng từ giữa câu hỏi và đoạn gold, rồi so độ sâu cần lấy (rank) để có đủ đoạn gold:
  - **Dense (bge-m3) không bị kéo xuống khi câu hỏi dùng từ khác.** Câu ít trùng từ phải lấy sâu hơn 5 ở 18% (dev4) và 11% (holdout4). Câu trùng nhiều từ: 18% và 31%.
  - BM25 bị ảnh hưởng nhẹ ở dev4: 31% so với 24%. Pipeline chỉ dùng BM25 để trộn ở cấp văn bản, còn Điều xếp bằng dense, nên ảnh hưởng này bị giảm.
- Nhóm paraphrase chỉ thiếu ngữ cảnh ở 1/16 câu (holdout4) và 1/22 câu (dev4). Điểm J của paraphrase (0,75) thấp chủ yếu vì câu trả lời: LLM diễn giải ý chưa đủ. Truy hồi không phải nguyên nhân chính.
- Không nên làm từ điển đồng nghĩa hay HyDE cho mọi câu: tốn thêm 1 lần gọi LLM mà không có lỗi tương ứng để sửa. Khi thật sự thiếu, truy vấn `need` của M2-AD đã tự chuyển sang thuật ngữ luật, ví dụ "bị đuổi việc vì tố cáo" → "đơn phương chấm dứt hợp đồng lao động… người tố cáo".

## Lỗi còn lại thực sự nằm ở đâu
Có 12 câu thiếu ngữ cảnh ở holdout4. Phân loại:

| Nhóm | Số câu | Mô tả |
|---|---|---|
| multi_doc | 5 | Bỏ sót **văn bản thứ hai**; 4 câu không gỡ được kể cả khi lấy K20 |
| multi_hop | 4 | Điều cần dùng ở rank 8–13; K20 gỡ được cả 4 |
| Khác | 3 | Mỗi nhóm 1 câu: single, paraphrase, hiệu lực |

Vì vậy, chỗ cần làm tiếp là **cách chọn văn bản thứ hai** (`select_docs`). Câu hỏi phức tạp nói chung không phải là chỗ cần sửa.

## Đề xuất (chưa đo, cần bộ đề mới để kiểm)
1. **Giữ M2-A-final làm mặc định.**
2. **Chỉ bật lượt 2 khi LLM báo thiếu**, và bỏ trường `need` khỏi prompt lượt 1 để không làm dài mọi câu trả lời. Khi đã báo thiếu thì gọi thêm 1 lần LLM nhỏ để viết truy vấn. Cách này giữ được phần lợi cho multi_doc mà không làm câu trả lời bình thường dài ra. [ƯT]
3. **multi_hop:** với văn bản top-1, khi câu hỏi có ≥2 vế thì lấy 8 Điều thay vì 5. Không mở rộng toàn bộ lên K20. [ƯT]

## Hạn chế
- holdout4 đã được dùng một lần, nên không còn mù để chấm các đề xuất ở trên.
- Mỗi nhóm câu chỉ 6–16 câu; chênh 1 câu tương đương 3–8 điểm phần trăm J.
- Bộ đề do một agent viết, chưa có người thứ hai rà; ground_truth chưa được kiểm độc lập.
- Time/Cost là [ƯT], tính theo công thức của rubric 06. `t_det` không được đo trong `adaptive.py`, nên cả hai bên tính bằng 0.
- Ngưỡng s1 (0,40/0,57) vẫn là ngưỡng hiệu chỉnh cho qwen3-0.6b, chưa hiệu chỉnh lại cho bge-m3.

## Nguồn
- Adaptive-RAG (chọn chiến lược truy hồi theo độ phức tạp câu hỏi): https://arxiv.org/abs/2403.14403
- Self-Ask: https://arxiv.org/abs/2210.03350 · IRCoT: https://arxiv.org/abs/2212.10509 · FLARE: https://arxiv.org/abs/2305.06983
- HyDE: https://arxiv.org/abs/2212.10496
