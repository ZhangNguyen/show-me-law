# Debate 3, vòng 3 (cuối): bên B kiểm toán holdout2

Ngày: 2026-11-30.
- **0 lời gọi LLM**, 0 OpenRouter.
- Không đọc `C:\AI\RAG`, không đọc `04_method_debate.md`.
- File của A trong `experiments\H\` chỉ được **đọc**.
- Từ vòng này được phép đọc lỗi từng câu của holdout2 (holdout2 coi như đã dùng xong).

Script mới: `experiments\H2\diag_h2.py` (0 LLM).

Ký hiệu:
- **[ĐO]**: đo thật.
- **[ƯT]**: ước tính theo rubric 06.

## (1) Đóng băng: hash và thứ tự thời gian [ĐO]

- **Hash:** `sha256sum` hiện tại của 12/12 file trong `FROZEN_round3.json` khớp hoàn toàn:
  - `h_core.py`, `llm.py`, `judge.py`, `rubric.py`, `protocol.py`, `suff.py`;
  - 6 file trong `vendor/`.
- **Thứ tự mtime:**

  | Thời điểm | Sự kiện |
  |---|---|
  | 23:21:41 | `holdout2_blind.jsonl` được tạo |
  | 23:39:18 | `h_core.py` sửa lần cuối (cổng C1) |
  | **23:43:00** | `FROZEN_round3.json` |
  | **23:45:31** | Run holdout2 đầu tiên (`e06base_s0`) |

- `runs/` không có artifact holdout2 nào trước 23:43.
- Cả `round3_stdout.txt` và `round3_resume_stdout.txt` đều in "round-3 frozen code unchanged".
- **Rủi ro còn lại, không kiểm được:** trong khoảng 23:21–23:43 không có log đọc file. Vì vậy chỉ chứng minh được rằng *không có run nào chạy trên holdout2 trước khi đóng băng*, không chứng minh được rằng không ai mở file.
- `suff.py` chạy giữa hai mẫu (23:49–23:50). Lần kiểm khi resume vẫn PASS, tức code không đổi sau đó.

## (2) Tính lại bằng `H2/protocol.py` từ file run của A [ĐO Perf; ƯT Cost/Time]

| | Tôi tính | A báo |
|---|---|---|
| Mốc r3+v3, Total | 7,78 | 7,80 |
| M2-A-final, Total | 8,04 | 8,05 |
| M2-A-final+C1, Total | 8,05 | 8,06 |
| final − mốc | ΔPerf −0,087 ± 0,161, **ΔTotal +0,26 ± 0,08** | −0,09 ± 0,16, +0,25 ± 0,08 |
| C1 − final | ΔPerf −0,01 ± 0,08, ΔTotal +0,01 ± 0,04 | giống |

- **Khớp.** Phần lệch ≤ 0,02 đến từ `t_det`: A đo lại đơn luồng, còn tôi lấy min qua các mẫu, vì `H2/h_core` không có các nút I1/I2 để đo lại.
- **Thêm một điểm:** Perf theo từng mẫu của M2-A-final dao động **7,89 ± 0,19** (độ lệch chuẩn giữa 2 mẫu), trong khi mốc chỉ ± 0,01. Tổng của hai mẫu là 7,98 và 8,11. Output ngắn (I2) có vẻ làm bộ sinh **kém ổn định** hơn. Với 2 mẫu, đây mới là tín hiệu.

## (3) 4 câu lỗi quota [ĐO]

**Run file:**
- 6 file holdout2 không còn bản ghi `"error"`.
- Không answer nào rỗng hoặc chứa chữ "limit".
- `llm_cache.json` của H có 2433 entry, 0 entry chứa "usage limit", "rate limit" hoặc "error:". Lỗi quota không bị cache như một output.
- Log cho thấy `e06final_s1` có `errors: 4` ở lượt đầu, và `errors: 0` sau khi resume lúc 00:59 (hạn mức reset 00:57).
- Không xác định được 4 câu nào được gọi lại, vì file lượt đầu đã bị ghi đè. Đây là hạn chế nhỏ.

**Lẫn cache luna/sol:**
- Tôi dựng lại prompt judge của cả 36 batch (6 file × 6 batch).
- **36/36 batch có trong cache dưới khóa `gpt-6.1-sol|…`**, 0 batch dưới khóa luna.
- Điểm trong `.judge_sol.json` trùng với output sol đã cache ở **190/190** câu.
- Kết luận: **không lẫn cache.**

## (4) R1 được áp dụng đúng, nhưng có lực thống kê thấp

- ΔPerf −0,09 ≥ −2 × 0,16 = −0,32, nên R1 đạt. Tính đúng.
- Tuy vậy, biên −0,32 Perf tương đương khoảng 3 câu trên 36. Với 2 mẫu và n = 36, R1 chỉ loại được những cấu hình tệ hẳn. "Không thua" ở đây nghĩa là **không phát hiện được thua**, chứ chưa phải đã chứng minh là bằng.
- A đã viết đúng tinh thần đó:
  - Total tuyệt đối 8,05 ± 0,23, cận dưới khoảng 7,6.
  - Một mẫu chỉ đạt 7,98.
  - Phần tăng +0,25 đến 100% từ Cost/Time [ƯT]. Tôi tính được +0,30 Cost/Time trên tổng +0,26.
- **Đồng ý:** M2-A-final *không* được báo là "đạt ≥ 8" mà không kèm điều kiện.

## (5) "Nút thắt là ngữ cảnh": đồng ý phần lớn, kèm 2 điều chỉnh

Chia 36 câu có đáp án theo ngữ cảnh của mốc (`diag_h2.py`). Điểm là trung bình 2 mẫu [ĐO].

| Nhóm | Số câu | A TB | J TB | Phần mất A | Phần mất J |
|---|---|---|---|---|---|
| DOC_MISS (văn bản gold không được chọn) | 2 (h2_pa_10, h2_md_06) | 0 | 0 | 2,0 | 2,0 |
| INDOC_MISS (có văn bản nhưng thiếu đoạn) | 6 | 0,36 | 0,42 | 3,8 | 3,5 |
| CTX_OK (đủ ngữ cảnh) | 28 | 0,90 | 0,90 | 2,9 | 2,7 |

- **Ngữ cảnh giải thích khoảng 2/3 phần mất** (A 5,8/8,8; J 5,5/8,2). Kết luận của A đúng về hướng.

**Điều chỉnh 1: thước đo "đủ ngữ cảnh" quá chặt.** Nó đòi *mọi* đoạn gold.
- h2_vr_01 và h2_vr_04 bị tính là thiếu chỉ vì không có câu "có hiệu lực thi hành", nhưng J = 1,0.
- Phần mất thật vì ngữ cảnh nằm chủ yếu ở 6 câu: pa_10, md_06, md_04, mh_01, mh_04, mh_05.

**Điều chỉnh 2: khoảng 1/3 phần mất nằm sau retrieval, nên không phải mọi tinh chỉnh sau retrieval đều vô ích.**
- **Nhãn phụ lục/danh mục:**
  - h2_ta_01: J = 1, A = 0. Gold là Điều 1 + "Bảng tương quan", hệ thống trích Điều 3.
  - h2_ta_02: J = 1, A = 0. Gold là Điều 1 + Phần II TTHC, hệ thống trích Điều 4.
  - Riêng 2 câu này mất 2 điểm A. Đây là lỗi chọn claim/nhãn: LLM trích Điều hiệu lực thay vì dòng trong phụ lục.
- **Multi-doc chỉ trích 1 văn bản:** h2_md_01. Ngữ cảnh có đủ 2 TB nhưng chỉ trích 99/TB-VPCP.
- **Trả lời thiếu vế:** h2_pa_03, h2_pa_07, h2_pa_09 có J = 0,5 dù ngữ cảnh đủ. C1 không cứu được trên holdout2 (hòa), và tôi chấp nhận kết quả đó.

**Phát hiện cụ thể có thể sửa:** regex dẫn chiếu `XREF` (`vendor/exp9_context.py`) có lookahead loại "Điều N" khi theo sau là "Thông tư/Nghị định/Luật…", để tránh nhầm Điều của văn bản khác.
- Lookahead này cũng loại luôn dẫn chiếu **nội bộ** dạng "điểm h, i, k khoản 2 Điều 2 **Thông tư này**". Kiểm trực tiếp: `XREF.findall(...) == []`.
- Hậu quả: h2_mh_05 không kéo được Điều 2, LLM báo insufficient, câu bị từ chối.
- **Sửa:** chấp nhận khi sau "<loại văn bản>" là "này".
- Phải kiểm trên dev / bộ mới, **không** trên holdout2.

h2_mh_01 thiếu "tổ chức phạt gấp 2 lần cá nhân" (Điều 4, quy định chung, không có dẫn chiếu tường minh). Gợi ý: với nghị định xử phạt, luôn kèm Điều "mức phạt tiền" của Chương I. Cần thiết kế từ dev.

## Kết luận

| Mục kiểm | Kết quả |
|---|---|
| (1) Đóng băng | Đạt (giới hạn: không kiểm được việc *mở file* trước 23:43) |
| (2) Số liệu | Tái lập được, lệch ≤ 0,02 |
| (3) Quota / cache | Sạch |
| (4) R1 | Đúng, nhưng lực thống kê thấp |
| (5) Nút thắt | Đồng ý "ngữ cảnh là nút thắt chính" (khoảng 2/3), với hai điều chỉnh ở trên |

Khuyến nghị chung với A: **M2-A-final, không C1**, báo là "Perf ngang mốc (khoảng 7,9), ≥ 8 chỉ nhờ Cost/Time [ƯT], cận dưới khoảng 7,6".

**Việc tiếp theo, thiết kế từ dev:**
1. Sửa `XREF` cho dẫn chiếu "… Điều N <loại> này".
2. Kéo Điều "quy định chung / mức phạt" cho nghị định xử phạt.
3. Ưu tiên claim từ dòng phụ lục khi câu hỏi hỏi nội dung bảng.

Không còn điểm tranh chấp chặn quyết định.

**CONVERGED**
