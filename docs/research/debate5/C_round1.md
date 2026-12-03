# Debate 5, bên C, vòng 1: sinh câu trả lời và kiểm số đo

Ngày 2026-12-01. Sinh câu trả lời bằng gpt-6-luna, chấm bằng judge gpt-6.1-sol, cả hai qua codex. Embedding bge-m3 chạy Ollama, có cache riêng. Chi phí 0 USD, không gọi OpenRouter.
Code và kết quả nằm trong `experiments/D5/C/` (danh sách ở §7). **[ĐO]** là số chạy thật; **[ƯT]** là số tính theo mô hình chi phí/độ trễ của rubric 06. Mọi ΔPerf là so cặp theo câu, dùng `H2/protocol.py` không sửa.

## 0. Tóm tắt
1. **Tái tạo baseline đạt.** holdout4 cho Perf 8,43 / Total 8,11, khớp từng câu. Trên dev5 (1 mẫu), Perf 8,69, Total 8,36; đủ ngữ cảnh 247/277.
2. **Hơn nửa phần Perf bị mất nằm ở câu đã đủ ngữ cảnh**: 0,72/1,28 trên dev5. Phần này thuộc khâu sinh, trích dẫn và cách báo `retrieved_refs`, không thuộc khâu truy hồi.
3. **Ứng viên của C, chính sách P ("giữ câu trả lời một phần")** [ĐO]:
   - ΔPerf +0,13 ± 0,06 trên dev5 (1 mẫu), +0,24 ± 0,11 trên holdout4 (2 mẫu).
   - Không thêm token, không thêm độ trễ.
   - Rủi ro: 1/24 câu không có đáp án bị tính là đã trả lời.
4. **Sửa prompt (v4, v5) không có lợi.** Phần tăng J bị nhiễu và bị phạt "thông tin thừa" ăn hết. Độ dài output tăng 34% làm Time giảm khoảng 0,5. Đề xuất giữ prompt v2 và giới hạn 60 từ.
5. **Kiểm số đo.**
   - R bị tính thiếu ở các khối "toàn văn", lệch +0,09 đến +0,20 Perf. Hai bên đem so phải cùng sửa cách tính này.
   - Mỗi câu chuyển từ thiếu sang đủ ngữ cảnh chỉ đáng khoảng +0,05 Perf.
   - Trên khoảng 75 câu, mức chênh tối thiểu phát hiện được (2SE) là 0,15–0,50.
   - TTFT p50 của chính baseline đã là 2,56 s trên holdout4, vượt trần 2,5 s [ƯT].

## 1. Tái tạo baseline (M2-A-final, bge-m3)
Code: `gen.py`, là bản sao luồng `adaptive.py --base`. Code chỉ import `H/h_core.py` để đọc, không sửa.

| Tập | Perf | Cost | Time | Total | Đủ ngữ cảnh | T p50/p95 (s) [ƯT] | TTFT p50 [ƯT] | USD/câu [ƯT] |
|---|---|---|---|---|---|---|---|---|
| holdout4, 2 mẫu (từ cache) | **8,43** | 7,65 | 7,93 | **8,11** | 62/74 | 3,67/4,82 | **2,56** | 0,00226 |
| holdout3, s0 | 9,13 | 7,85 | 8,01 | 8,53 | 39/42 | 3,60/4,45 | 2,51 | 0,00211 |
| dev4, s0 | 8,69 | 8,11 | 8,20 | 8,42 | 146/161 | 3,33/4,41 | 2,44 | 0,00192 |
| **dev5, s0** | **8,69** | 7,94 | 8,10 | **8,36** | 247/277 | 3,46/4,60 | 2,49 | 0,00204 |

- Trên holdout4, answer, cited_refs và điểm judge trùng 100% với `h4base_*`.
- Số câu đủ ngữ cảnh trên dev4 và holdout3 khớp với tài liệu 09.

## 2. Perf mất ở đâu (0 LLM, `deficit.py`)
Thiếu hụt = 10 − Perf, tách theo thành phần của rubric, tính trên câu có đáp án [ĐO]:

| dev5 (277 câu) | Tổng | A | B | R | J | U |
|---|---|---|---|---|---|---|
| Tất cả | 1,28 | 0,27 | 0,26 | 0,23 | 0,47 | 0,04 |
| Đủ ngữ cảnh (247 câu) | **0,72** | 0,14 | 0,16 | **0,17** | 0,25 | 0,01 |
| Thiếu ngữ cảnh (30 câu) | 0,55 | 0,14 | 0,11 | 0,06 | 0,22 | 0,03 |

- Trên holdout4: tổng 1,57, gồm 0,78 ở câu đủ ngữ cảnh và 0,79 ở câu thiếu.
- Riêng paraphrase trên holdout4, câu đủ ngữ cảnh mất 0,22, câu thiếu chỉ mất 0,08.

### Phân loại 18 câu đủ ngữ cảnh nhưng J < 2 ở ít nhất 1 mẫu (holdout4, base)
| Nguyên nhân | Câu | Số câu |
|---|---|---|
| Nhiễu: hai mẫu cho 2 và 1 | sg_05, pa_08, pa_12, mh_03, mh_15, md_10, vr_04 | 7 |
| Bỏ sót điều kiện hoặc vế phụ (cả hai mẫu J=1) | pa_11, pa_13, mh_04, md_03, md_09, vr_03 | 6 |
| Sai cực tính "Có." cho câu hỏi "còn hiệu lực không?" | md_14 | 1 |
| Từ chối dù đủ ngữ cảnh: không nối từ đời thường với thuật ngữ luật (máy X-quang là thiết bị bức xạ) | pa_09 | 1 |
| Có thể đáp án chuẩn hoặc judge sai: trả lời đúng theo văn bản nguồn mà vẫn bị trừ | pa_10, vr_06, md_13 | 3 |

- Ví dụ ở md_13: văn bản nguồn ghi QĐ 789 ngày 09/3/**2025**. Mẫu trả lời trung thành với nguồn được J=1; mẫu ghi sai thành 2026 lại được J=2.
- Kết luận: giới hạn 60 từ chỉ là một phần nguyên nhân, khoảng 6 câu bỏ sót. Phần còn lại là nhiễu và judge.

### Từ chối nhầm câu trả lời một phần
- Prompt v2 yêu cầu "không đủ thì insufficient=true". Vì vậy câu hỏi nhiều vế mà thiếu một vế bị từ chối **cả câu**, dù câu trả lời đã có trích dẫn hợp lệ. Hệ quả: J=0, A=B=0, mất U.
- Trên dev5 có 24 câu không có đáp án [ĐO]:
  - 4 câu bị cổng chặn;
  - LLM từ chối 19 câu, trong đó **18 câu có 0 claim** và chỉ 1 câu có claim (h2_un_01);
  - 1 câu (ho_un_04) đã bị baseline trả lời sai sẵn.
- Ngược lại, câu có đáp án mà LLM từ chối thì phần lớn vẫn có claim hợp lệ. Đây là cơ sở để tách hai loại.

## 3. Ứng viên đã đo

| Ứng viên | Thay đổi | Tập | ΔPerf ± SE | ΔTotal ± SE | Ghi chú |
|---|---|---|---|---|---|
| **P** | `--policy partial`: chỉ từ chối khi không còn claim nào kiểm được; câu `insufficient` mà còn quote hợp lệ thì vẫn giữ. 0 token, 0 lời gọi thêm | **dev5**, 1 mẫu | **+0,13 ± 0,06** (phần có đáp án +0,17, phần không có đáp án −0,03) | +0,07 ± 0,03 | Thêm 10 câu có đáp án được trả lời. 1/24 câu không có đáp án bị tính là đã trả lời (h2_un_01) |
| P | như trên | holdout4, 2 mẫu | **+0,24 ± 0,11** | +0,12 ± 0,06 | mh_11, md_04, md_11 từ J=0 lên J=1 ở cả 2 mẫu; 0 câu không có đáp án bị lọt |
| P | | holdout3 / dev4 | +0,26 ± 0,19 / +0,05 ± 0,09 | | |
| v4 | Prompt: đủ mọi vế kèm điều kiện, 60 từ cho **mỗi** vế, cấm trả lời trống "Có/Không", nối từ đời thường với thuật ngữ luật, cho trả lời một phần | holdout4, 1 mẫu | −0,14 ± 0,23 (có đáp án **+0,36**; không có đáp án **−0,50**) | **−0,24 ± 0,11** | 4/6 câu không có đáp án bị "trả lời" kèm trích dẫn. Token ra +34%, Time −0,48 |
| v5 | v4 bỏ hai ý "trả lời một phần" | holdout4, 1 mẫu | −0,05 ± 0,17 | **−0,22 ± 0,08** | Tăng 4 câu (pa_09, pa_11, md_10, vr_06), giảm 9 câu: thêm rào đón, chi tiết thừa ("Chưa thể kết luận chắc chắn" làm pa_01 từ 2 xuống 0) |

**Đề xuất của C:**
- Nhận P.
- Bỏ v4 và v5, giữ prompt v2 và giới hạn 60 từ.
- Với 4 lỗi sinh đã chẩn đoán, prompt viết đủ ý hơn có sửa được (pa_09 và md_14 ở v4), nhưng judge sol phạt rào đón và thông tin thừa mạnh tương đương. Tính tổng thì bằng 0, trong khi Time luôn mất khoảng 0,5.
- Các yếu tố liên quan đến P [ĐO]:
  - P giữ nguyên lời gọi LLM, nên không đổi tỉ lệ đủ ngữ cảnh hay token.
  - Rủi ro duy nhất là câu không có đáp án mà LLM vẫn trích dẫn được.
  - Ở cả 2 câu bị lọt (h2_un_01 trên dev, và các câu của v4), nội dung trả lời đã nói rõ "không có căn cứ cho BV 103 / Đà Nẵng…". Câu như vậy đạt yêu cầu theo chính ground truth ("từ chối hoặc nói rõ không có căn cứ"). Nhưng U của rubric chỉ xét trích dẫn, nên vẫn bị phạt.

## 4. Kiểm số đo (áp dụng cho A, B và chính C)

### 4.1 R bị tính thiếu ở khối "toàn văn" [ĐO]
- Văn bản ngắn được đọc nguyên văn được báo trong `retrieved_refs` là một ref với `article=""`, nên mọi Điều gold nằm trong đó đều bị tính là miss R@10.
- Trên dev4, câu đủ ngữ cảnh có 252 ref gold: 189 trúng@10, 59 chỉ nằm trong khối "toàn văn", 3 nằm ở hạng >10.
- Cách sửa chỉ đổi phần báo cáo (`gen.py --refs expand`): khối "toàn văn" được báo thành các Điều của văn bản đó, xếp theo hạng dense. Prompt và câu trả lời giữ nguyên.

| Tập | ΔPerf do sửa cách báo R |
|---|---|
| dev4 | +0,20 ± 0,03 |
| holdout3 | +0,10 ± 0,04 |
| holdout4 | +0,09 ± 0,03 |
| dev5 | +0,16 ± 0,02 |

**Đây không phải cải tiến chất lượng.** Nếu A hoặc B đổi số câu đọc "toàn văn" (ví dụ `WHOLE_LOW`, K, `SHORT2`), R sẽ đổi vì cách báo chứ không vì truy hồi. Vì vậy hai bên đem so cặp phải dùng cùng một cách báo. Đề xuất: holdout5 chấm cả hai bên với `refs=expand`.

### 4.2 Sàn nhiễu và mức chênh tối thiểu phát hiện được (`mde.py`) [ĐO]

| So sánh | ΔPerf ± SE | SD mỗi câu | Câu đổi | 2SE ở n=75 | 2SE ở n=150 |
|---|---|---|---|---|---|
| holdout4: base s1 − s0 (cùng cấu hình, đối chứng null) | −0,03 ± 0,075 | 0,65 | 13/74 | 0,15 | 0,11 |
| holdout3: final s1 − s0 (null) | −0,19 ± 0,21 | 1,37 | 5/42 | 0,32 | 0,22 |
| holdout4: M2-AD − base (2+2 mẫu) | +0,05 ± 0,13 | 1,15 | 21/74 | 0,27 | 0,19 |
| holdout3: M4f − final (2+2 mẫu) | +0,15 ± 0,33 | 2,17 | 9/42 | 0,50 | 0,35 |

**Hệ quả:**
- Trên holdout5 khoảng 75–80 câu, một thay đổi truy hồi phải đạt ΔPerf ≥ 0,3–0,5 thì mới vượt 2SE.

**Quy đổi "đủ ngữ cảnh → Perf":**
- Câu thiếu ngữ cảnh vẫn được điểm một phần: trung bình mất khoảng 4,9/10, trong khi câu đủ ngữ cảnh mất khoảng 0,9/10.
- Vì vậy mỗi câu được cứu chỉ đáng khoảng **+0,05 Perf** trên 74 câu. Số đã đo khớp với mức này:
  - M4f trên holdout3: +3 câu đủ ngữ cảnh → +0,15.
  - M2-AD trên holdout4: +2,5 câu → +0,05.
- Muốn thắng chỉ bằng độ đủ ngữ cảnh thì cần **thêm ròng khoảng 6–10 câu đủ ngữ cảnh** trên holdout5 [ƯT, ngoại suy]. A và B cần nêu rõ con số này khi báo các mức tăng kiểu "+3 câu đủ ngữ cảnh".

### 4.3 Nhiễu judge (sol chấm lại độc lập bằng nonce, holdout4) [ĐO]
- **Chấm lại cùng một câu trả lời:** 95–96% câu giữ nguyên điểm (3/74 và 4/74 câu đổi điểm). Perf lệch +0,02 đến +0,10 chỉ do judge.
- **Kết luận đảo theo lần chấm:** cùng cặp v5 − base, lần chấm thứ nhất cho −0,05, lần chấm lại cho +0,02.
- **Lan nhiễu sang câu không đổi:** judge chấm theo lô 6 câu và có cache. Chỉ cần một câu trong lô đổi, cả lô bị chấm lại. Ví dụ: P không đổi h4_md_10, nhưng câu này vẫn từ 1 lên 2 vì nằm cùng lô với md_11.
  - Hệ quả là SE của các ứng viên đổi ít câu (như P) bị **đánh giá thấp**, vì các câu không đổi được tính lệch 0 một cách giả tạo. Đồng thời các câu không đổi lại bị cộng nhiễu.
  - Đề xuất cho holdout5: mỗi cấu hình chấm **2 lần sol độc lập** (nonce) rồi lấy trung bình, và báo riêng phần chênh do judge.

### 4.4 Overfit dev5
- Tiền lệ: M4f trên dev4 cho +1,16, nhưng trên holdout3 chỉ còn +0,15, tức khoảng 13% (debate 4).
- Toàn bộ dev5 đã bị xem, kể cả bởi C: P và v4/v5 được thiết kế từ lỗi trên holdout4.
- Đề xuất A và B cùng báo:
  1. ΔPerf **tách riêng** nhóm câu đã dẫn tới thay đổi và nhóm còn lại; nhóm còn lại ít lệch hơn.
  2. Số câu **bị kém đi**. Câu kém đi ít bị thiên vị chọn lọc hơn câu tốt lên.
  3. Số biến thể đã thử. Chọn bản tốt nhất trong k bản trên dev5 làm phồng mức chênh lên khoảng +1 SE khi k≈5.

### 4.5 Các điểm khác cần biết khi đọc số
- **U rất nặng ở nhóm câu không có đáp án.** Phần này lấy trung bình trên chỉ khoảng 6 câu, nên mỗi câu bị lọt mất **0,125 Perf**, gần bằng 1 câu có đáp án đi từ 0 lên điểm tối đa (0,135). Mọi thay đổi làm LLM "dễ trả lời" hơn phải báo riêng `dPerf_unans`.
- **Trần TTFT p50 ≤ 2,5 s gần như đã chạm** [ƯT, theo mô hình wall của rubric]: baseline đạt 2,56 s trên holdout4 và 2,49 s trên dev5. Mỗi 1k token vào thêm khoảng +0,07 s. Phương án tăng ngữ cảnh của A và lượt 2 của B dễ bị loại vì ràng buộc cứng này, chứ không phải vì Perf. Cần xem lại định nghĩa TTFT trước vòng 3.
- Cost và Time trong mọi bảng là [ƯT], tính từ token thật.

## 5. Sự cố (ghi để minh bạch)
- **Ghi nhầm vào cache của H.** `gen.py` bản đầu import `H/h_core`, và h_core đã nạp `H/llm.py` dưới tên `llm`. Vì vậy khoảng 200 lời gọi luna (base dev4/holdout3, 13:36–13:50) đã ghi thêm vào `experiments/H/llm_cache.json`. Đây là vi phạm luật "không sửa H/". Đã sửa: `gen.py` nạp `D5/C/llm.py` trước, kèm assert.
- **`experiments/H/llm_cache.json` hiện bị hỏng** (toàn byte 0, 2,5 MB, mtime 13:50), có thể do lần ngắt lúc ghi. C **không** tự khôi phục vì luật cấm sửa H/.
  - Bản sạch trạng thái 12:46 (3.308 mục) có ở `experiments/D5/A/llm_cache.json`; C dùng bản sao read-only `D5/C/seed_H.json`.
  - **Cần orchestrator quyết định có khôi phục hay không.** Code nào còn import `H/llm.py` sẽ crash khi đọc cache này.
- **Codex treo sau khi đã ghi kết quả.** Một số lời gọi mất 100–240 s. `D5/C/llm.py` đã đổi sang đọc file `-o` ngay khi có nội dung rồi dừng tiến trình.

## 6. Việc C đề nghị cho vòng 2 / 3
1. **Cấu hình C:** M2-A-final + P. Không đổi prompt, không đổi retrieval. Nếu A hoặc B thắng thì C đề nghị gộp P vào cấu hình đó, vì P độc lập với tầng truy hồi.
2. **Giao thức holdout5** (đăng ký trước):
   - `refs=expand` cho mọi cấu hình.
   - ≥2 mẫu luna × 2 lần chấm sol cho mỗi cấu hình.
   - Báo `dPerf_ans` và `dPerf_unans` riêng.
   - Kiểm TTFT p50 ≤ 2,5 s.
   - Thắng khi ΔPerf > 2SE.
3. **Vòng 2 C sẽ làm:**
   - Đo mẫu thứ hai của P trên dev4 và holdout3.
   - Thử P giữ lại câu `insufficient` chỉ khi có ≥2 claim hợp lệ, để chặn trường hợp như h2_un_01 (0 LLM).
   - Chạy lại các số của A và B bằng `refs=expand` và chấm lại bằng nonce.

## 7. File
`experiments/D5/C/`:
- **Sinh:** `gen.py` (`--prompt v2|v4|v5`, `--policy strict|partial`, `--refs block|expand`, `--no-llm`), `llm.py`.
- **Chấm:** `judge.py` (`--nonce`), `cmp.py` (protocol H2, so cặp theo nhóm).
- **Phân tích 0 LLM:** `deficit.py`, `suff.py`, `mde.py`, `rmiss.py`, `rfull.py`, `refswap.py`, `lat.py`, `merge5.py`, `diag_j.py`, `abst_scan.py`.
- **Kết quả** trong `runs/`:
  - `base_s0_{dev4,holdout3,holdout4}`, `base_s1_holdout4`, `P_s{0,1}_*`, `v4_s0_holdout4`, `v5_s0_holdout4`.
  - `*RX*`: R báo theo cách expand.
  - `*_dev5`: gộp 3 tập.
  - `*.judge_sol.json`; `*.judge_sol_n5.json` là lần chấm lại.
  - `suff_*.json`.
