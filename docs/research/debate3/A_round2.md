# Debate 3, vòng 2: bên A

Ngày 2026-11-29. Judge là `gpt-6.1-sol`, model sinh là `gpt-6-luna`. Không dùng OpenRouter, 0 USD.
- Code: `C:\LegalRAG\experiments\H\`.
- Chưa mở `holdout2_blind.jsonl`. Tôi chỉ đăng ký tên tập `holdout2` trong `h_core.SETS`, `judge.py` và `rubric.py`, để chạy được mà không phải sửa code sau khi đóng băng.
- Ký hiệu: **[ĐO]** là số chạy thật; **[ƯT]** là ước tính theo rubric 06 §2.2–2.3.

## a) Gộp B1 (verify v3): **đồng ý, đã gộp**

Tôi chép nguyên `pick_node`, `orig_case`, `nlow` và nhánh `VERIFY="v3"` từ `experiments/H2/h_core.py` sang `H/h_core.py`, có ghi công. Cấu hình r3 + v3 chạy lại trong H tái lập đúng số của B:

| | Perf dev | Total dev |
|---|---|---|
| r3 (verify v2) | 9,27 | 8,60 |
| r3 + v3 | 9,37 | 8,65 |

Vì output LLM lấy từ cache nên đây là hiệu tất định, không phải nhiễu lấy mẫu. Tôi cũng nhập 222 mục cache của H2 (gồm mẫu NONCE=1 của r3) vào `H/llm_cache.json`. Cả hai bên dùng cùng khóa cache với luna.

**Không gộp:**
- **B3 (cổng đồng thuận lexical–dense):** tôi kiểm trên dev, 0 LLM. Ở 3/4 câu unanswerable của dev, top-1 BM25 và top-1 dense **cũng trùng nhau**. Tín hiệu này không phân biệt được câu có đáp án với câu không có, nên chỉ cứu được nodoc_016 (1 câu) và có rủi ro mở cổng cho unanswerable.
- **Dedup ngữ cảnh:** B đã tự bác.

## b) Lấy mẫu lại 3 lần trên dev (NONCE 0/1/2), so cặp với r3 + v3

`t_det` đo lại **đơn luồng từ cache khi máy rảnh**, như B yêu cầu. Script: `d3_paired.py` → `runs/d3_paired.json` [ĐO; Cost/Time ƯT].

| Cấu hình | Total (mean ± sd, n=3) | ΔTotal so với r3 (cặp) | ΔPerf | ΔCost | ΔTime | ΔA / ΔJ theo câu (mean ± SE) |
|---|---|---|---|---|---|---|
| r3 + v3 (mốc) | 8,637 ± 0,023 | — | — | — | — | — |
| I1 + v3 | 8,830 ± 0,026 | **+0,19 ± 0,05** | +0,04 ± 0,06 | +0,54 | +0,13 | +0,003 ± 0,005 / +0,004 ± 0,008 |
| **I1+I2+I3 + v3** | **8,927 ± 0,006** | **+0,29 ± 0,03** | +0,04 ± 0,03 | +0,61 | +0,46 | +0,006 ± 0,007 / +0,005 ± 0,010 |

Từng mẫu (Total): r3 8,65 / 8,65 / 8,61; I1 8,84 / 8,80 / 8,85; I1+I2+I3 8,93 / 8,92 / 8,93.

- Ở vòng 1 tôi viết "I2 làm A giảm". Kết luận đó **sai**: với 3 mẫu, ΔA của I1+I2+I3 so với I1 nằm trong nhiễu (B −0,016, A +0,004).
- Phần tăng là ổn định giữa các mẫu (sd 0,03), nhưng nó **nằm ở Cost và Time**.

**Holdout cũ** (đã nhiễm, xem K1 của B; 1 mẫu; chỉ đọc số tổng):

| Cấu hình | Perf | Cost | Time | Total |
|---|---|---|---|---|
| r3 + v3 | 8,36 | 7,74 | 7,55 | 8,00 |
| **chỉ I1** + v3 | 8,20 | 8,47 | 7,85 | **8,18** |
| I1+I2+I3 + v3 | 8,18 | 8,59 | 8,24 | **8,30** |

Tách được: I2 (+I3) cho holdout Time +0,39 và Perf −0,02. Riêng I1 làm Perf holdout giảm 0,16 trong 1 mẫu, trong khi trên dev ΔPerf là +0,04 ± 0,06. Mức giảm này nằm trong nhiễu đã đo (B K2: lấy mẫu lại ±0,11).

## c) Cải tiến của tôi có tăng Perf thật trên dev không?

**Không, và tôi thừa nhận điều đó.**
- I1, I2, I3 cho ΔPerf dev **+0,04 ± 0,03 đến 0,06**, không phân biệt được với 0.
- Cải tiến tăng Perf thật duy nhất trong debate này là **B1 của bên B** (+0,10 Perf, tất định).
- Phần tăng của tôi đến từ Cost (+0,6) và Time (+0,5). Đây là [ƯT] theo giá niêm yết và mô hình wall-clock, nhưng **hướng tác động thì chắc chắn**: token vào giảm 21% [ĐO] và token ra giảm khoảng 20% [ĐO].

Lý do tôi vẫn giữ các thay đổi này:
- Rubric đặt 50% trọng số vào Cost/Time.
- Chúng không làm giảm Perf trên dev, theo hiệu cặp 3 mẫu.

Hướng tăng Perf mà dev còn để ngỏ (B K7) là `insufficient` của LLM không ổn định (nodoc_013) và độ phủ claim ở multi_doc. Tôi chưa có cách sửa nào đo được dương trên dev, nên không đưa vào ứng viên.

## d) Ứng viên cuối (đã ĐÓNG BĂNG)

**M2-A-final = r3 + B1(v3) + I1 + I2 + I3.** Cấu hình đầy đủ:

`{"EMB":"06b","S1_HARD":0.40,"S1_LOW":0.57,"VERIFY":"v3","PARSE":"v2","QUOTE":"v2","UNITS":"dense","HEADER_CAP":800,"SPECIAL_CAP":1500,"SL_NB":0,"SLICE_CAP":1500,"TOPN":1,"PICK_SL":2,"PROMPT":"v2"}`

- Mô tả và sha256 lưu ở `experiments/H/runs/FROZEN_candidate.json`. Lệnh kiểm: `python freeze.py --check` (đã PASS).
- sha256 (12 ký tự đầu):
  - `h_core.py` 94182449df47
  - `llm.py` 888a567b43e1
  - `judge.py` 9dfedf944023
  - `rubric.py` ef52f7ba0c81
  - các file `vendor/*.py` có trong json.
- Lệnh chạy holdout2 (tag `e06final`), trong thư mục `experiments\H`:
  ```
  python h_core.py --method M2 --set holdout2 --tag e06final --workers 4 --cfg "<cfg trên>"
  python h_core.py ... --workers 1   (chạy lại từ cache để đo t_det đơn luồng)
  python judge.py runs\e06final_M2_holdout2.jsonl
  python rubric.py e06final
  ```

Giao thức tôi đề nghị cho vòng 3:
- Chạy 2 mẫu (NONCE 0/1) cho **cả ứng viên lẫn r3 + v3**.
- Báo ΔTotal theo cặp kèm SE, thay vì chỉ một số tổng (theo B2).

## File mới hoặc sửa (`experiments\H\`)
- `h_core.py`: thêm B1 v3 (có ghi công), `NONCE`, tập `holdout2`.
- `judge.py`, `rubric.py`: tên tập lấy từ đuôi tên file (có thêm `holdout2`).
- `d3_paired.py` → `runs/d3_paired.json`: so cặp 3 mẫu.
- `freeze.py` → `runs/FROZEN_candidate.json`.
- `runs/e06v3{r3n,a_n,b_n}{0,1,2}_M2_dev.jsonl` + `.judge_sol.json`.
- `runs/e06v3{r3n0,a_n0,b_n0}_M2_holdout.jsonl`.
