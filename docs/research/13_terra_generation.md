# 13. Thử model sinh câu trả lời gpt-6.1-terra (effort medium) thay luna low

Ngày 2026-12-02, người dùng yêu cầu thử. Code ở `experiments/D7/terra/`. Đây là bản sao runner của D6/final, chỉ đổi model ở bước sinh câu trả lời; judge vẫn là sol.

**Thiết lập:**
- **K1T** = K1, nhưng hai lượt sinh câu trả lời dùng `gpt-6.1-terra` effort medium qua codex (0 USD). Prompt, truy hồi và luật P2/R giữ nguyên.
- Đánh giá trên holdout5 và holdout6, tổng 200 câu, mỗi câu 2 mẫu, so cặp với K1 (luna low) đã có sẵn. Không tinh chỉnh gì nên dùng lại hai bộ đã chấm vẫn được, nhưng **đây không phải lượt chấm mù có đăng ký trước**.

## Kết quả [ĐO]
| | holdout5 | holdout6 |
|---|---|---|
| Perf K1 → K1T | 8,73 → 8,60 | 8,75 → 8,42 |
| **ΔPerf ± SE** | **−0,14 ± 0,17** | **−0,34 ± 0,23** |
| Câu có đáp án bị từ chối nhầm (2 mẫu) | 4 → **13** | 4 → **16** |
| J trung bình ở câu có trả lời | 1,62 → 1,67 | 1,68 → 1,71 |
| Tỉ lệ đạt J = 2 ở câu có trả lời | 0,63 → 0,67 | 0,70 → 0,71 |
| Độ dài câu trả lời trung bình (ký tự) | 279 → 239 | 299 → 241 |
| Câu không có đáp án được từ chối đúng | 16/16 → 16/16 | 16/16 → 16/16 |
| Tỉ lệ chạy lượt 2 | 15% → 19% | 11% → 19% |

Gộp cả hai bộ: ΔPerf khoảng **−0,24 ± 0,14** (khoảng −1,7 SE). **Không tốt hơn, có xu hướng tệ hơn.**

## Vì sao
- **Terra quá thận trọng.** Số câu có đáp án mà terra từ chối nhầm tăng gấp 3–4 lần (4 → 13 và 4 → 16). Mức tăng này xóa phần lợi mà R và P2 mang lại.
- **Khi chịu trả lời, terra viết tốt hơn một chút**: J tăng khoảng +0,03 đến +0,05, tỉ lệ J = 2 tăng từ 0,63 lên 0,67. Nhưng câu trả lời lại **ngắn hơn**, nên vấn đề "thiếu ý" không được giải quyết.
- **Chi phí khi chạy thật [ƯT]:** terra trên OpenRouter giá 1 USD / 5 USD cho mỗi triệu token (vào/ra), gấp khoảng 4 và 3,3 lần mức giá trong mô hình rubric. Vì vậy chi phí thật khoảng **0,011 USD/câu**, chưa tính token suy nghĩ của mức medium, **vượt trần 0,005**.
  - Con số 0,003 USD mà `score_final` in ra dùng giá của rubric, không phải giá terra.
- Thêm một lưu ý: sol cùng thế hệ 6.1 với terra, nên judge có thể thiên vị terra. Dù vậy terra vẫn thua.

## Kết luận
**Không dùng terra.** Giữ luna low cho S-J60.

Nếu muốn thử tiếp hướng "model mạnh hơn", phải giải quyết việc từ chối nhầm trước, vì đây là nguyên nhân chính khiến terra thua. Có hai cách:
- sửa prompt để model chỉ từ chối khi thật sự không có căn cứ;
- chỉ dùng model mạnh cho lượt 2.

Sau đó chấm lại trên bộ đề mù mới.
