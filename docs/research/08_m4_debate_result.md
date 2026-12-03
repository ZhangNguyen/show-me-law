# 08. Debate 4 (M4: mở rộng ngữ cảnh theo cấu trúc): kết quả

Ngày: 2026-11-30.

**Kết luận: giữ M2-A-final.** M4f và M4g không tăng chất lượng có ý nghĩa thống kê trên holdout3 mù.

Biên bản:
- `docs/research/debate4/A_round{1,2}.md`, `B_round{1,2}.md`
- `docs/research/debate4/final_holdout3.md`

Code: `experiments/H` (A, đóng băng trong `runs/FROZEN_d4.json`) và `experiments/H2` (B, `run_final_h3.py`). Chi phí 0 USD.

## Chấm cuối trên holdout3

Holdout3 (`data/eval/holdout3_blind.jsonl`) gồm 48 câu, lấy từ 44 file, verify PASS. Mỗi cấu hình chạy 2 mẫu. Câu trả lời sinh bằng gpt-6-luna, judge là gpt-6.1-sol. Hash được kiểm trước khi chạy.

| | M2-A-final | M4f | M4g |
|---|---|---|---|
| Total (= Total-sửa) | **8,42 ± 0,17** | 8,41 ± 0,18 | 8,31 ± 0,18 |
| Perf | 8,75 | 8,91 | 8,82 |
| Đủ ngữ cảnh | 36/42 | 39/42 | 39/42 |
| ΔPerf so với M2-A-final | — | +0,15 ± 0,33 (hòa) | +0,07 ± 0,31 (hòa) |

- Cả ba cấu hình đều có Total ≥ 8. Tính theo cận dưới Total − 2SE thì chỉ M2-A-final (8,07) và M4f (8,06) còn ≥ 8. Phần Cost/Time trong Total là ước tính.
- M4f lấy đủ ngữ cảnh thêm 3 câu và cứu được 4 câu multi_hop/multi_doc. Nhưng nó mất 2 câu vì bước verify/abstain: ở h3_ta_04 câu trả lời đúng vẫn bị từ chối. Token tăng khoảng 10% ăn hết phần Perf tăng.
- Trên dev4, ΔPerf của M4f là +1,16. Con số này là cận trên do chọn câu đã soi, và **không tái lập** trên holdout3. Đây đúng là rủi ro overfit mà B cảnh báo ở vòng 1 và vòng 2.

## Còn đáng làm

1. Làm verify/abstain ổn định khi ngữ cảnh đổi. Đây là điều kiện để M4f có giá trị.
2. Chặn race ghi cache embedding khi chạy song song. Lần chạy 1 bị hỏng `qemb_06b.npz`; B đã khôi phục cache và chạy lại.
3. Muốn so các chênh lệch cỡ ±0,3 thì cần bộ eval mù lớn hơn (≥150 câu), hoặc nhiều mẫu hơn.

## Hạn chế

- n=48 và chỉ 2 mẫu.
- ground_truth của holdout3 chưa có người thứ hai rà.
- Cost/Time chưa đo trên Cloudflare.
- Điểm holdout3 (8,42) cao hơn holdout2 (8,05) với cùng M2-A-final. Độ khó giữa các bộ chênh nhau, nên không so được điểm tuyệt đối giữa hai bộ.
