# Debate 6, bên C, vòng 1: sinh câu trả lời và kiểm toán

Ngày 2026-12-02. **Kết luận ngắn: ở hướng 3, không có ứng viên Jev nào đáng chấm.** K1 gần như đã chạm trần ở khâu quyết định trả lời hay từ chối. Jev không phân biệt được câu trả lời yếu khi chỉ thấy câu hỏi, câu trả lời và trích dẫn.

- Chi phí: 0 lời gọi codex. Jev: 185 lần gọi, **0,005513 USD [ĐO]** (trần 0,010 USD).
- Mọi số dưới đây đo trên dev6, là dữ liệu **đã soi**. Chưa có số nào trên dữ liệu chưa soi.

Code và dữ liệu ở `experiments/D6/C/`:
- `c_dump.py`: dựng lại base/K1 chỉ từ cache.
- `c_labels.py`: tái tạo số và dựng nhãn.
- `c_feat.py`: tín hiệu miễn phí.
- `c_jev.py`: Jev.
- Kết quả trong `runs/`: `repro.json`, `labels.json`, `items.json`, `jev_scores.json`, `jev_report.json`. Cache và ledger Jev: `jev_cache.json`, `jev_ledger.jsonl`.

## 1. Tái tạo K1 [ĐO]

| Phép kiểm | Kết quả |
|---|---|
| Chạy lại `final_core.run_set` (bản sao trong D6/C, cache LLM là bản sao của D5) cho base và K1 × 2 mẫu × {dev4, holdout3, holdout4, holdout5}. So bản ghi (answer, cited_refs, abstain, retrieved_refs, pass2) với `D5/final/runs` | **16/16 file trùng 100%** (802/802 bản ghi mỗi cấu hình), 0 lời gọi codex |
| Perf từ file run và judge (`H2/protocol.py`), holdout5 | base 8,152 → K1 8,732, **ΔPerf +0,581 ± 0,186**, khớp báo cáo 11 |
| Như trên, dev5 | 8,885 → 9,170, **+0,285 ± 0,085**, khớp |
| Ràng buộc K1, holdout5 [ƯT] (mô hình của `score_final.constraints`) | 0,00288 USD/câu; p50 3,85 s; p95 7,25 s; chữ đầu p50 2,57 s. Báo cáo 11 ghi 3,86 s và 2,58 s, lệch 0,01 s do làm tròn |

## 2. Nhãn có sẵn trên dev6 [ĐO]
Đơn vị là lượt chạy (câu × mẫu). Có 802 lượt: 738 lượt câu có đáp án và 64 lượt câu không có đáp án.

| | dev4+h3 (hiệu chỉnh) | h4+h5 (kiểm) | dev6 |
|---|---|---|---|
| Câu có đáp án, K1 từ chối | 5 | 4 | **9 / 738 (1,2%)** |
| Câu có đáp án, cổng s1 từ chối nhầm | 0 | 0 | 0 |
| Câu có đáp án, đã trả lời, J = 0 / 1 / 2 | 4 / 48 / 349 | 7 / 95 / 226 | 11 / 143 / 575 |
| Câu có đáp án, J < 2, không chạy lượt 2 | 50 | 89 | 139 |
| Câu không có đáp án bị trả lời (lọt) | 2 (cùng là `ho_un_04` ở cả 2 mẫu; base cũng lọt câu này) | 0 | 2 |
| Câu không có đáp án bị cổng s1 chặn trước LLM | 6 | 8 | 14 |
| Lượt chạy có lượt 2 | 40 | 50 | 90, trong đó **46 là câu không có đáp án** |

### Nhiễu nhãn
Đây là nhiễu giữa 2 mẫu luna của cùng một câu.
- Trong các câu có J < 2 ở ít nhất một mẫu, **11/34 (cal) và 24/65 (chk)** chỉ yếu ở một mẫu.
- Lượt 2 chỉ chạy ở **7 câu có đáp án (dev4+h3) và 18 câu (h4+h5)**.

## 3. Hướng 3: trần lợi ích nếu quyết định hoàn hảo (0-LLM, oracle) [ĐO trên nhãn, trần là ƯT]

| Tập | Oracle: mọi lượt từ chối nhầm thành câu trả lời hoàn hảo | Oracle: mọi câu trả lời J < 2 thành J = 2 (chỉ phần J) |
|---|---|---|
| dev4 | +0,128 | +0,255 |
| holdout3 | 0 | +0,188 |
| holdout4 | 0 | +0,473 |
| holdout5 | **+0,179** | +0,656 |

**Đọc bảng:**
- Ngay cả oracle cho quyết định trả lời/từ chối cũng chỉ đạt +0,18 trên holdout5, nhỏ hơn 2SE ≈ 0,37.
- Trên thực tế, các câu trả lời bị từ chối nhầm phần lớn là "ngữ cảnh không có…" và 0 trích dẫn. Hiện ra cũng chỉ được phần U (khoảng 0,75 / lượt), tức khoảng **+0,02**.
- Mỗi câu không có đáp án bị lọt mất khoảng 0,047 Perf (holdout5 có 8 câu, 2 mẫu).
- → **Không thể thắng bằng hướng 3.** Phần trần lớn nằm ở câu trả lời J < 2, thuộc vùng truy hồi hoặc lượt 2 (A/B).

## 4. Thử Jev làm kiểm toán câu trả lời [ĐO]

**Cách gọi:**
- state = `QUESTION + ANSWER + QUOTES`, trong đó QUOTES là các quote của chính câu trả lời. Không đưa khối ngữ cảnh vào, để rẻ.
- Trung vị 613 ký tự.
- 4 câu hỏi gộp trong 1 request:
  - `complete` (noul): trả lời đủ mọi vế;
  - `grounded` (noul): mọi ý có trong quote;
  - `partial` (noul): có ít nhất một quy định cụ thể trả lời được một vế;
  - `quality` (score 0–2).
- Instruction bằng tiếng Anh, có câu chặn prompt injection.

### 4a. Phát hiện câu trả lời yếu (J < 2) để gửi sang lượt 2
- Quần thể: câu có đáp án, đã trả lời, không chạy lượt 2.
- Mẫu phân tầng: 45 câu J < 2 và 45 câu J = 2 (cal); 20 + 20 (chk).
- Biến thể đã thử: 4 câu hỏi Jev và 7 tín hiệu miễn phí.

| AUC (J < 2) | complete | grounded | partial | quality | độ dài câu trả lời (miễn phí) | độ dài câu hỏi (miễn phí) |
|---|---|---|---|---|---|---|
| cal dev4+h3 (n = 90) | **0,653** | 0,543 | 0,395 | 0,549 | 0,689 | 0,527 |
| chk h4+h5 (n = 40) | **0,541** | 0,480 | 0,619 | 0,565 | 0,472 | 0,569 |

- Toàn quần thể (390 / 302 lượt), tín hiệu miễn phí tốt nhất: độ dài câu trả lời 0,70 / 0,58; số trích dẫn 0,62 / 0,58; s1 0,60 / 0,53.
- **Kết luận: loại.**
  - Jev ≤ 0,65 trên cal và 0,54 trên chk (SE khoảng 0,06 / 0,09), không vượt mốc 0,68–0,70.
- Lý do:
  - J < 2 phần lớn là **sai so với đáp án chuẩn** (sai Điều, sai cơ quan) trong khi quote vẫn đúng nguyên văn. Khi không có đáp án chuẩn, Jev không thấy được lỗi này.
  - Muốn Jev thấy thì phải đưa ngữ cảnh vào (khoảng 6,6k token), mà như vậy thì vượt trần USD (§6).

### 4b. Quyết định trả lời hay từ chối (thay hoặc bổ sung P2)
- Quần thể: 55 lượt K1 từ chối sau LLM, gồm 9 câu có đáp án và 46 câu không có đáp án.
- AUC (có đáp án so với không): quality 0,866; complete 0,57; partial 0,57; grounded 0,43.
- Dù vậy, **mọi câu không có đáp án đều có 0 trích dẫn kiểm được**, nên P2 (cần ≥ 2 trích dẫn) đã chặn chúng mà không cần Jev.
- Vùng Jev có thể thêm giá trị là "insufficient + đúng 1 trích dẫn":
  - Có 3 lượt, đều là câu có đáp án: `h5_pa_08` s1 (partial 0,94), `h5_md_16` s0 (0,14), `nodoc_013` s0 (0,11).
  - Lợi tối đa ≤ +0,04 Perf trên holdout5. Ngưỡng mà chọn trên chính 3 điểm này thì là overfit. **Loại.**

### 4c. Bỏ lượt 2 cho câu không có đáp án (tiết kiệm cost/p95)
- 46/90 lượt chạy lượt 2 là câu không có đáp án, và kết cục vẫn là từ chối.
- Quần thể này dùng tín hiệu miễn phí, chưa chạy Jev:
  - "lượt 1 có ≥ 1 trích dẫn" tách được với AUC 0,90.
  - Nhưng nếu bỏ lượt 2 khi lượt 1 có 0 trích dẫn thì **mất 8 lượt cứu câu có đáp án**, trong đó `h2_mh_05` và `h4_sg_11` đi từ J 0 lên 2 ở cả 2 mẫu.
- Phần tiết kiệm chỉ khoảng 6% số câu × 1 lời gọi (khoảng 0,0001 USD/câu [ƯT]). Phần mất là phần Perf chính của K1. **Loại** theo thứ tự Perf trước.
- **Cảnh báo:** độ dài câu hỏi tách câu không có đáp án với AUC **0,977**. Đây là **dấu vết của người viết đề** (câu không có đáp án ngắn), không phải tín hiệu thật.

### 4d. Độ trễ và token Jev [ĐO, 185 lần gọi từ VN, khoảng 700 token]
- p50 0,849 s, p95 0,925 s, max 1,865 s.
- Token ≈ 0,307 × ký tự state + 525 (khoảng 130 token cho mỗi câu hỏi kèm instruction). Tức khoảng **3,26 ký tự tiếng Việt / token**.
- Chi phí khoảng 3,0e-5 USD cho mỗi item gồm 4 câu hỏi.
- Gọi lại cùng input thì trúng cache, không tốn.
- Sự cố: `jev.py` gặp `WinError 5` khi `os.replace` cache (file bị khóa tạm). Lần gọi đã trả tiền vẫn được ghi ledger và cache. Tôi vá bằng retry **trong `c_jev.py`**, không sửa `common/jev.py`. A và B nên làm tương tự, nếu không thì một lượt chạy song song có thể chết giữa chừng.

## 5. Biến thể đã thử, tổng kết
- Jev: 4 câu hỏi × 2 quần thể (câu trả lời yếu, câu bị từ chối).
- Luật miễn phí: 7 tín hiệu cho câu yếu, luật "1 trích dẫn", luật "bỏ lượt 2 khi 0 trích dẫn".
- Ứng viên nghiêm túc: **0**. Vì vậy không gọi LLM.

## 6. Kiểm toán sẵn cho A và B (dùng ở vòng 2)

**1. Trần USD có tính Jev [ƯT].** Phần dư dưới 0,003 USD của K1:
- dev4 0,00075; holdout3 0,00057; **holdout4 0,00020; holdout5 0,00012 USD/câu**.
- Quy ra token Jev cho mỗi câu, nếu gọi ở **mọi câu**: 17,8k / 13,6k / **4,9k / 2,9k**.
- Ngữ cảnh lượt 1 trung vị 18–23k ký tự, tức khoảng 6–7k token Jev, khoảng 0,00028 USD.
- → **Gate dùng toàn bộ ngữ cảnh lượt 1 cho mọi câu sẽ vượt trần trên tập kiểu holdout4/5.** Ứng viên phải tính tiền Jev theo phân bố của holdout5 (tập nặng nhất), không lấy trung bình dev6.

**2. Nhãn "thiếu ngữ cảnh / cần lượt 2" rất ít và bị lẫn:**
- Chỉ 7 + 18 câu có đáp án từng chạy lượt 2.
- 46/90 lượt chạy lượt 2 là câu không có đáp án.
- Gate nào học trên nhãn pass2/abstain thì dễ học "câu ngắn = không có đáp án" (AUC 0,977, là dấu vết bộ đề). Phải báo AUC **riêng cho câu có đáp án**.

**3. Nhãn J < 2 nhiễu:**
- 32–37% câu yếu chỉ yếu ở 1 trong 2 mẫu. Một gate tất định (Jev cho cùng xác suất với cùng input) không thể vượt mức trần do nhiễu này.
- Nên dùng nhãn theo câu (trung bình 2 mẫu) và báo SE.

**4. Overfit:**
- Ngưỡng phải chọn trên dev4+h3 rồi khóa lại trước khi xem h4+h5. Báo cả hai số và số biến thể đã thử.
- Bộ chk h4+h5 cũng đã soi ở debate 5, nên chỉ holdout6 là sạch.

**5. Độ trễ:**
- Số 0,85 / 0,93 s của tôi chỉ đúng cho state khoảng 700 token.
- Ở state 6–10k token phải đo lại. Không được ngoại suy.
- Nếu gate tuần tự trên nhánh lượt 2 thì cộng thẳng vào p95 (hiện là 7,25 s, trần 10 s).

**6. Lợi ích tối đa:**
- Oracle phần J ở các câu J < 2 của holdout5 là +0,66. Đó là trần của mọi cải tiến truy hồi/lượt 2, chưa tính phần lượt 2 làm hỏng.
- Một gate Jev muốn thắng 2SE (khoảng 0,37) thì phải lấy được hơn nửa trần này.

## 7. Lập trường vào vòng 2
- Hướng 3: **"không dùng Jev"** cho quyết định trả lời/từ chối và kiểm toán câu trả lời. Giữ P2 và verify v3.
- Đổi vai chính sang **kiểm toán A/B** theo §6, và viết `PREREG_holdout6.md`.
- Ngân sách Jev còn 0,0045 USD, để dành cho việc kiểm chéo số Jev của A/B ở vòng 2, ví dụ gọi lại từ cache để xác nhận tất định, hoặc đo độ trễ ở state lớn.
