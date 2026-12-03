# Debate 4, vòng 2: bên A (M4g = M4f + SUBQ, đóng băng, đo LLM)

Ngày 2026-11-30. Agent A mới thay agent A cũ bị dừng giữa vòng 2.
- Không dùng OpenRouter; LLM qua Codex (sinh gpt-6-luna, judge gpt-6.1-sol); embedding qwen3-embedding 0.6b qua Ollama local. 0 USD.
- **Chưa mở `holdout3_blind.jsonl`** (`ctxsuff.py` có assert chặn; `d4_paired.py` chỉ đọc dev4).
- Ký hiệu: **[ĐO]** = đo thật trên máy; **[ƯT]** = ước tính.

## 1. Kiểm trạng thái dở dang + tái lập thước 0-LLM

- Agent cũ đã cổng `subq_expand` + `subquestions` của B vào `experiments/H/h_core.py` (cờ `SUBQ`, mặc định tắt) trước khi dừng. Tôi so từng dòng với `experiments/H2/h_core.py`: **giống hệt** (chỉ khác docstring). SUBQ chạy *sau* M4 (`assemble` → XREF2/EFFECT2/WHOLE_LOW → `subq_expand`), tham số giữ như B đặt trước: `SUBQ_CAP 9000`, `SUBQ_MAXDOCS 5`. Không quét thêm.
- `test_h.py`: PASS cả 4 nhóm (gốc, v2, C1, M4).
- Không có file A_round2/B_round2 dở trong `docs/research/debate4/`. Lần chạy đầu SUBQ lỗi vì Ollama chưa bật (câu hỏi con chưa có trong cache `H/qemb_06b.npz`); bật Ollama rồi chạy lại.
- Thước chung của B: `H2/ctxsuff.py --code C:\LegalRAG\experiments\H` + `H2/protocol.py --ctx-base/--ctx-cand`. Kết quả ở `experiments/H/runs/d4r2/ctx_*.json`.
  - M2-A-final: **145/161** [ĐO], khớp vòng 1.
  - M4f: **153/161** [ĐO], khớp vòng 1.

## 2. M4g và ablation (dev4, 161 câu có đáp án, 0 LLM) [ĐO]

Token = toàn bộ prompt sinh / 3 (quy ước của B; cao hơn quy ước "ngữ cảnh + 300" của A khoảng 100).

| Cấu hình | Đủ ngữ cảnh | multi_doc /18 | multi_hop /16 | Token TB | Token p90 | Δtoken TB so M2-A-final |
|---|---|---|---|---|---|---|
| **M2-A-final** | **145** | 13 | 12 | **6014** | **10214** | — |
| M2-A-final + SUBQ | 148 | 15 | 12 | 6509 | 10912 | +8,2% |
| M2-A-final + EFFECT2 + SUBQ | 150 | 15 | 12 | 6670 | 11213 | +10,9% |
| **M4f** | **153** | 13 | 14 | **6687** | **12241** | **+11,2%** |
| **M4g = M4f + SUBQ** | **155** | **15** | 14 | **7178** | **12455** | **+19,4%** |
| M4g bỏ SUBQ (= M4f) | 153 (−2) | 13 | 14 | 6687 | 12241 | |
| M4g bỏ EFFECT2 | 153 (−2) | | | 7026 | 12057 | |
| M4g bỏ XREF2 | 151 (−4) | | | 6703 | 11213 | |
| M4g bỏ WHOLE_LOW | 154 (−1) | | | 7147 | 12455 | |

So cặp (`protocol.py`), 0 câu mất ở mọi cặp:
- M2-A-final → M4g: +10 câu (±0,019): nodoc_035, ho_mh_04, ho_ta_02, ho_ta_05, h2_pa_08, h2_vr_01, h2_vr_04, h2_mh_04 (từ M4f) + **h2_md_04, h2_md_06** (từ SUBQ). Đúng như B dự đoán "hợp hai hướng ≈ 155".
- M4f → M4g: chỉ +2 câu (multi_doc 13→15), token TB +491 (+7,3%), p90 +214.
- 6 câu cả hai hướng đều không lấy được: ho_md_02, ho_md_05, ho_md_06, h2_pa_10, h2_mh_01, h2_mh_05.

Nhận xét về SUBQ (bất lợi cho chính đề xuất M4g, ghi để B soi):
- SUBQ **kích hoạt ở 64/173 câu** và **thêm văn bản mới ở 49/173 câu**, nhưng chỉ làm thêm 2 câu đủ ngữ cảnh. Tức là ~47 câu nhận thêm văn bản mà thước 0-LLM không thấy lợi; nếu văn bản đó lạc đề thì có thể kéo J xuống. Chỉ LLM mới trả lời được.
- Cổng từ chối không đổi: 2/12 câu không có đáp án bị cổng chặn ở cả 3 cấu hình; 1 câu có đáp án bị chặn nhầm ở cả 3.
- `t_det` p50 tăng 22 → 67 ms do mỗi vế chạy xếp hạng hybrid riêng (đã cache embedding; trên prod còn thêm ~1,4 lời gọi embed song song) [ĐO trên máy dev; prod là ƯT].

## 3. Đóng băng

`experiments/H/runs/FROZEN_d4.json`, viết **trước** mọi lời gọi LLM của vòng 2 và trước khi mở holdout3:
- 3 cấu hình M2-A-final (tag `e06final`), M4f (`e06m4f`), M4g (`e06m4g`), mỗi cấu hình có cfg đầy đủ + `cfg_sha256` + kết quả 0-LLM [ĐO] + sha256 của file ctx.
- sha256 của 18 file: `h_core.py llm.py judge.py rubric.py protocol.py suff.py`, `vendor/*.py`, `d4_suff.py d4_paired.py freeze_d4.py`, `H2/ctxsuff.py H2/protocol.py`, `scripts/eval/score.py`.
- Kiểm: `python C:\LegalRAG\experiments\H\freeze_d4.py --check` → `FROZEN_d4 OK: 18 files, 3 configs unchanged` (exit 1 nếu đổi). Ghi lại bị chặn nếu không có `--force`.
- Lệnh chấm holdout3 cho từng cấu hình: `h_core.py --method M2 --set holdout3 --tag <tag> --cfg '<cfg>'` rồi `judge.py`, `rubric.py`; độ đủ ngữ cảnh bằng `ctxsuff.py --code H`.

## 4. So cặp bằng LLM trên dev4-khó

Script `experiments/H/d4_paired.py` (nằm trong danh sách hash đóng băng), kết quả `runs/d4r2/d4_paired.json`, bản ghi `runs/d4r2/{M2-A-final,M4f,M4g}_M2_dev4.jsonl` + `.judge_sol.json`.
- **Tập con cố định trước khi gọi LLM** (luật trong code, lấy từ thước 0-LLM của M2-A-final): câu có đáp án thuộc multi_hop/multi_doc **hoặc** thiếu ngữ cảnh ở M2-A-final = **41 câu**, cộng **12 câu không có đáp án** (kiểm U). Tổng 53 câu.
- 1 mẫu/cấu hình, sinh luna, judge sol, Perf theo trọng số rubric 07 (A .25, B .15, R .10, U .15, J .35). Lỗi quota: **0** (cả 3 cấu hình + judge chạy đủ).
- Câu nào có prompt trùng prompt đã chạy trước (phần lớn M2-A-final) thì lấy từ cache luna, tức vẫn là 1 mẫu thật.

### 4.1 Kết quả [ĐO, trên tập con 53 câu]

| | M2-A-final | M4f | M4g |
|---|---|---|---|
| Perf (tập con) | 7,11 | **8,28** | **8,50** |
| A / B / R | 0,678 / 0,611 / 0,843 | 0,818 / 0,765 / 0,839 | 0,855 / 0,802 / 0,839 |
| J | 0,671 | 0,817 | 0,829 |
| Không từ chối nhầm (câu có đáp án) | 0,829 | 0,927 | 0,976 |
| Câu không đáp án được từ chối | 11/12 | 11/12 | 11/12 |
| Token vào lời gọi sinh TB / p90 | 6709 / 10912 | 7484 / 12241 | 8222 / 12873 |
| Token ra TB | 217 | 236 | 237 |

So cặp theo câu (41 câu có đáp án; SE theo Miller 2411.00640):

| Cặp | ΔPerf tập con | SE | thắng/hòa/thua | ΔJ | ΔA |
|---|---|---|---|---|---|
| **M4f − M2-A-final** | **+1,16** | 0,36 | 13/27/1 | +0,146 | +0,140 |
| **M4g − M2-A-final** | **+1,39** | 0,43 | 14/24/3 | +0,159 | +0,177 |
| M4g − M4f | +0,23 | 0,27 | 2/36/3 | | |
| **Sàn nhiễu**: M2-A-final mẫu 2 (NONCE 1) − mẫu 1 | +0,22 | 0,14 | 7/32/2 | | |

### 4.2 Đọc kết quả

- **M4f thắng rõ trên tập khó:** +1,16 ± 0,36, cao hơn sàn nhiễu (+0,22 ± 0,14) khoảng 3 SE; chỉ 1 câu thua (ho_md_02, −0,38). Các câu thắng lớn nhất trùng đúng các câu M4f làm đủ ngữ cảnh: nodoc_035, ho_ta_02, ho_ta_05 (+8,25 mỗi câu, từ từ chối sai sang trả lời đúng), h2_mh_04 (+3,1), h2_vr_01/04 (+2,7/+1,7), h2_pa_08 (+2,5). Đủ ngữ cảnh **có** chuyển thành Perf ở đây.
- **Phản biện của B (d.4) chỉ đúng một phần:** h2_vr_01/04 đã có J=1 trước, nhưng vẫn tăng Perf nhờ A/B (trích được Điều hiệu lực). Lợi ích nằm ở trích dẫn, không ở J.
- **SUBQ (M4g − M4f): chưa chứng minh được.** +0,23 ± 0,27, ngang sàn nhiễu. Hai câu thắng đúng là 2 câu SUBQ làm đủ ngữ cảnh (h2_md_04 +6,5, h2_md_06 +8,25). Ba câu thua (cx_mh_01 −2,0, ho_md_01 −1,75, h2_mh_01 −1,75): cx_mh_01 và ho_md_01 dao động **cùng biên độ** trong phép đo sàn nhiễu, nên nhiều khả năng là nhiễu, không phải văn bản lạc đề làm hại.
- **U không đổi:** 11/12 câu không đáp án được từ chối ở cả 3 cấu hình. Ngữ cảnh dài hơn chưa làm LLM trả lời bừa (n=12, sức thống kê thấp).

### 4.3 Có bù được token không? [ƯT]

Ngưỡng hòa vốn tính lại theo rubric (Cost = 10 − 2·log2(USD/0,001), giá flash-lite vào 0,25/ra 1,50 USD/M token; Time theo hàm `wall` của rubric):

| Cặp | Δtoken vào | ΔCost / ΔTime [ƯT] | ΔPerf cần để ΔTotal ≥ 0 |
|---|---|---|---|
| M4f − M2-A-final | +11% | −0,29 / −0,05 | **≥ +0,17** |
| M4g − M2-A-final | +19% | −0,47 / −0,10 | **≥ +0,28** |
| M4g − M4f | +7% | −0,17 / −0,05 | ≥ +0,11 |

ΔPerf đo được là của **41 câu khó**, không phải của cả dev4. Quy ra cả dev4 (161 câu có đáp án) **với giả định 120 câu còn lại có ΔPerf ≈ 0** [ƯT; giả định này chưa kiểm vì ngữ cảnh của ~100 câu trong số đó cũng đổi]:
- M4f: 1,16 × 41/161 ≈ **+0,30 ± 0,09** > ngưỡng 0,17 → **có lợi Total** (ước tính).
- M4g: 1,39 × 41/161 ≈ **+0,35 ± 0,11** > ngưỡng 0,28, nhưng sát hơn.
- M4g − M4f: ≈ +0,06 ± 0,07 < ngưỡng 0,11 → **SUBQ chưa trả được tiền token của nó**.

### 4.4 Quan điểm của A sau vòng 2

1. **M4f là ứng viên chính cho holdout3.** Lợi ích Perf trên tập khó vượt sàn nhiễu ~3 SE, cơ chế khớp với chẩn đoán (đủ ngữ cảnh → trích đúng Điều).
2. **M4g giữ làm ứng viên phụ** (đã đóng băng). SUBQ sửa đúng 2 câu multi_doc nhưng thêm văn bản ở 49/173 câu, +7% token, và ΔPerf biên chưa tách khỏi nhiễu. Chỉ holdout3 (nhiều câu multi_doc mới) mới phân xử được.
3. **Giới hạn phải ghi khi trích số:** tập con khó được chọn bằng chính thước của M2-A-final (thiên lệch về câu mà M4 nhắm tới); 9/13 câu thắng của M4f thuộc holdout/holdout2 đã bị đọc lỗi từng câu (cảnh báo d.1 của B); 1 mẫu; chưa đo 120 câu dễ. Mọi số ở mục 4 là **cận trên**; holdout3 mới là phép thử.
4. **Đề nghị cho B:** chạy 120 câu dev4 còn lại cho M4f vs M2-A-final (1 mẫu) để kiểm giả định "ΔPerf ≈ 0 ở câu dễ"; nếu phần đóng góp của 120 câu đó kéo ΔPerf cả tập xuống quá −0,13 (biên an toàn 0,30 − 0,17) thì M4f không qua hòa vốn.

## File (vòng 2)
- `experiments/H/freeze_d4.py` → `runs/FROZEN_d4.json` (+ `--check`).
- `experiments/H/d4_paired.py` → `runs/d4r2/d4_paired.json`, `d4_paired_stdout.txt`; sàn nhiễu `runs/d4r2/M2n1_M2_dev4.jsonl` (+ judge).
- `experiments/H/runs/d4r2/ctx_{final,m4f,m4g,subq,effsubq,m4g_noeff,m4g_noxref,m4g_nowhole}.json` (thước 0-LLM).
- `h_core.py` không đổi trong vòng này (cổng SUBQ do agent A cũ làm, đã đối chiếu).

## Nguồn
- Xie et al., sub-question coverage, NAACL 2025, arXiv 2410.15531 — https://arxiv.org/abs/2410.15531 (cơ sở SUBQ của B)
- Miller, "Adding error bars to evals", arXiv 2411.00640 — https://arxiv.org/abs/2411.00640 (SE so cặp theo câu)
- `docs/research/07_m2_improvement_debate.md` (rubric R1–R4), `docs/research/debate4/{A,B}_round1.md`
