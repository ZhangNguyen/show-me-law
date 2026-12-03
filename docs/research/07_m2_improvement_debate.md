# 07. Debate cải thiện M2: kết quả

Ngày: 2026-11-30. Debate có 3 vòng giữa A (tác giả M2) và B (phản biện); orchestrator chuyển lập luận giữa hai bên. Kết thúc: **CONVERGED**.
- Biên bản đầy đủ: `docs/research/debate3/{A,B}_round{1,2,3}.md`.
- Code: `experiments/H/` (A) và `experiments/H2/` (B, giao thức chấm chung `protocol.py`).
- Chi phí: 0 USD. LLM sinh dùng gpt-6-luna, judge dùng gpt-6.1-sol, cả hai qua Codex; embedding là qwen3-embedding 0.6b chạy Ollama.

## Kết quả cuối trên holdout2 mù

Holdout2 (`data/eval/holdout2_blind.jsonl`) gồm 40 câu từ 33 file, do một agent độc lập viết mà không xem code pipeline. Mỗi cấu hình chạy 2 mẫu. Cả ba cấu hình được đóng băng bằng hash trước khi chạy holdout2. B đã tự tính lại điểm, lệch so với A không quá 0,02.

| | Mốc r3+v3 | **M2-A-final** | +C1 |
|---|---|---|---|
| Total (= Total-sửa, R1 đạt) | 7,80 | **8,05** | 8,06 |
| Perf | 7,98 | 7,89 | 7,88 |
| Cost / Time [ƯT] | 7,41 / 7,82 | 8,13 / 8,28 | 8,10 / 8,37 |
| Ngữ cảnh đủ đáp án [ĐO] | 28/36 | 27/36 | 27/36 |
| ΔTotal so với mốc (so cặp) | — | +0,25 ± 0,08 | +0,26 ± 0,08 |
| ΔPerf so với mốc (so cặp) | — | −0,09 ± 0,16 (hòa) | hòa |

**Khuyến nghị:** dùng M2-A-final, gồm r3 + verify v3 + I1 (cắt ngữ cảnh) + I2 (output gọn) + I3 (mọi Điều được dùng phải có claim). Không thêm C1 vì C1 hòa với M2-A-final.

**Cách diễn đạt khi trích số 8,05:** "≥8 nhờ Cost/Time ước tính; Perf ≈ 7,9". Cận dưới (Total − 2SE) khoảng 7,6. Hai mẫu cho 8,05 và 7,98.

## Đã chứng minh

- Cải tiến Perf thật duy nhất là **verify v3** của B: nhãn lấy theo khối được trích, so quote không phân biệt hoa/thường. Trên dev, Perf tăng 0,10.
- I1, I2, I3 không đổi Perf (ΔPerf ≈ 0, đo 3 mẫu trên dev). Phần tăng Total đến từ token: token vào giảm 21%, token ra giảm khoảng 20% (ĐO). Quy đổi ra USD và giây vẫn là ước tính.
- Rubric gốc thưởng sai trường hợp "Perf giảm nhưng Total tăng". Đã sửa: R1 chỉ cộng Cost/Time khi ΔPerf ≥ −2SE; R2 báo Total kèm SE; R3 báo thêm độ đủ ngữ cảnh.
- Loại hai hướng, đều có số đo:
  - B3, cổng từ chối theo đồng thuận BM25/dense: hai bên đồng thuận ở 95/99 câu nên tín hiệu không phân biệt được.
  - Dedup ngữ cảnh và retry khi `insufficient`: cả hai làm điểm dev giảm.
- Holdout cũ (`holdout_blind.jsonl`) đã nhiễm vì các vòng trước đọc lỗi từng câu, nên không dùng để phân xử nữa. Holdout2 nay cũng coi như đã dùng xong.

## Nút thắt còn lại: retrieval / ngữ cảnh

Độ đủ ngữ cảnh là 99% trên dev nhưng chỉ 75–78% trên holdout2, tức dev đã bị tối ưu quá mức. Đây là nguồn của khoảng 2/3 phần điểm A/J bị mất. Nhóm multi_hop chỉ đủ ngữ cảnh ở 2/5 câu, J đạt 0,4–0,5.

Việc tiếp theo, ưu tiên từ trên xuống:
1. **Bug XREF:** dẫn chiếu nội bộ dạng "Điều 2 Thông tư này" bị bỏ sót (mh_05).
2. Mở rộng ngữ cảnh cho câu nhiều Điều/nhiều văn bản: theo dẫn chiếu, hoặc đọc nguyên văn bản khi độ tin cậy thấp.
3. Nhãn phụ lục: ở ta_01 và ta_02, J=1 nhưng A=0.
4. multi_doc chỉ trích 1 văn bản.
5. Cần một bộ eval mù mới (holdout3) để đo các cải tiến trên. Không tune trên holdout2.

## Hạn chế

- Cost/Time là ước tính: giá flash-lite, token = ký tự/3, độ trễ Workers AI/Vectorize giả định. Chưa đo trên Cloudflare thật.
- n=40 và chỉ 2 mẫu. Perf của final dao động giữa 2 mẫu (±0,19) nhiều hơn mốc.
- `ground_truth` của holdout2 chỉ do một agent tự kiểm, chưa có người thứ hai rà.
- Recall của 0.6b mới đo bằng weight Ollama, chưa đo bằng Workers AI.
