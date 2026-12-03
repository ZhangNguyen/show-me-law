# Debate 5, bên C, vòng 2: kiểm toán A2 và R, chốt P, nháp đăng ký trước holdout5

Ngày 2026-12-01. Bên C không sửa file nào của A, B, H hay H2. Bên C chỉ đọc kết quả của A và B, rồi phát lại đúng các mẫu đã sinh của B từ cache của B ở chế độ chỉ đọc (`LLM_PRIMARY`, `LLM_CACHE_ONLY=1`). Toàn bộ code nằm trong `experiments/D5/C/`. Lời gọi codex mới chỉ gồm sol chấm lại và chấm các câu P giữ trên mẫu của B.
**[ĐO]** là số chạy thật; **[ƯT]** là số theo mô hình độ trễ và chi phí của rubric 06.

## 0. Tóm tắt
| Câu hỏi kiểm toán | Kết quả [ĐO] | Hệ quả |
|---|---|---|
| (1) A2 và R có lợi giả do cách tính R không? | **Không.** R của B: dev5 +0,270 → +0,269 khi dùng `refs=expand`. A2: thành phần R đóng góp Δ = 0,000, vì `run_llm.py` của A đặt 10 Điều dense lên đầu `retrieved_refs` ở cả hai nhánh | Δ của A và B giữ nguyên. Riêng Perf tuyệt đối của A **không so được** với số theo protocol |
| (2a) A2 có overfit không? | Trên h3+h4, **0,325 trong 0,362** đến từ 15 câu A đã soi (`why_dev5_base`). 101 câu chưa soi chỉ cho **+0,04 ± 0,08** (10 câu kém đi, 11 câu tốt lên). Riêng holdout4: câu đã soi +0,40, câu chưa soi +0,02 | Lợi của A2 nằm gần hết ở các câu thiếu ngữ cảnh đã dùng để thiết kế. Dự báo holdout5 khoảng **+0,1 đến +0,2** [ƯT], dưới ngưỡng 2SE |
| (2b) R có overfit không? | dev4: câu đã soi (bị từ chối) +0,12; 155 câu chưa soi có **0 câu đổi**. R chỉ tác động lên câu bị từ chối | Rủi ro overfit thấp vì cờ bật lượt 2 có sẵn từ base. Rủi ro thật là tỉ lệ câu bị từ chối trên holdout5 |
| (2c) Nhiễu judge trên các câu đổi | A2: 10/205 điểm J đổi, Δ +0,362 → +0,393 (trung bình 2 lần chấm +0,378). R: phần J 0,095 → 0,101 và 0,114 → 0,114 (1 và 2 lần đổi trên 13 câu) | Cả hai đứng vững khi chấm lại |
| (3) P cuối | **P2: chỉ giữ câu trả lời `insufficient` khi có ≥ 2 claim kiểm được.** Chặn được cả 2 câu không có đáp án bị lọt. Kết hợp với R: **R+P2 = +0,258 ± 0,088**, so với R đơn +0,239 | Dùng R+P2. Dùng P2 riêng khi không có R |
| Ràng buộc chữ đầu (base + 0,10 s) | A2: chữ đầu p50 2,546 → **2,667 s (+0,121)** [ƯT]. R: +0,02 (số của B). P2: +0 | **A2 vượt ràng buộc** tương đối 0,02 s. Cần A1 hoặc bản cắt nhẹ hơn |

## 1. Thống nhất cách tính R
- `expand_refs.py` áp `refs=expand` lên file chạy của bất kỳ bên nào.
- Tự kiểm: trên holdout4, kết quả trùng 80/80 câu với `gen.py --refs expand`.

| | ΔPerf ± SE, cách tính cũ | ΔPerf ± SE, `refs=expand` | Perf base (cũ → expand) |
|---|---|---|---|
| R − base (B, dev5, 2 mẫu) | +0,270 ± 0,084 | **+0,269 ± 0,084** | 8,73 → 8,89 |
| A2 − base (A, h3+h4, 1 mẫu) | +0,362 ± 0,145 | không đổi (Δ thành phần R = 0,000) | — |

Thành phần của Δ A2 trên câu có đáp án (`a2audit.py`): A +0,122, B +0,085, J +0,136, U +0,019, R 0,000.

## 2. Kiểm overfit theo nhóm câu đã soi và chưa soi
Định nghĩa "đã soi":
- A2: các câu trong `D5/A/runs/why_dev5_base.jsonl`, tức 30 câu thiếu ngữ cảnh A đã đọc để thiết kế A2.
- R: các câu trong `D5/B/runs/rescue0_base.json`, tức các câu bị từ chối mà B đã đọc.

Cách tính: câu không đổi có d = 0, mẫu số là toàn bộ câu có đáp án của tập.

| | Nhóm | n | Câu đổi | ΔPerf mỗi câu ± SE | Đóng góp vào Δ tập | Tốt lên / kém đi |
|---|---|---|---|---|---|---|
| A2, h3+h4 | đã soi | 15 | 9 | +2,52 ± 0,83 | **+0,325** | 9 / 0 |
| | chưa soi | 101 | 21 | +0,04 ± 0,08 | **+0,037** | 11 / 10 |
| A2, holdout4 | đã soi / chưa soi | 12 / 62 | 8 / 17 | +2,46 / +0,02 | +0,399 / +0,017 | 8/0, 8/9 |
| R, dev4 | đã soi / chưa soi | 6 / 155 | 3 / 0 | +3,33 / 0 | +0,124 / 0 | 3/0, 0/0 |
| R, holdout4 | đã soi / chưa soi | 5 / 69 | 5 / 2 | +7,23 / +0,03 | +0,489 / +0,024 (chỉ do lan nhiễu judge) | 5/0, 2/0 |

Đọc bảng:
- **A2 không làm hỏng câu chưa soi**: lệch ròng khoảng 0, số câu tốt lên và kém đi cân nhau. Nhưng toàn bộ phần lợi nằm ở đúng các câu dùng để tìm ra lỗi.
- Trên holdout5, phần lợi của A2 = (số câu thiếu ngữ cảnh) × (tỉ lệ sửa được trên câu **chưa thấy**) × khoảng 2,5 / n.
- Tiền lệ M4f: sửa đúng 3 câu thiếu trên holdout3, ra +0,15 Perf.
- Dự báo [ƯT]: holdout5 có khoảng 13% câu thiếu ngữ cảnh, như h3+h4. Nếu tỉ lệ sửa trên câu chưa thấy là 1/3 đến 2/3, ΔPerf ≈ +0,04 + (0,1 đến 0,2), tức khoảng **+0,15 đến +0,25**. Ngưỡng 2SE trên khoảng 90 câu với 2 mẫu là 0,25–0,3.
- **R** có cơ chế khác: R không đụng tới câu không bị từ chối. Phần lợi bằng tỉ lệ câu có đáp án bị từ chối × mức cứu khoảng +5,7/câu.
  - dev5: 4,7% → +0,27.
  - holdout4: 6,8% → +0,49.
  - Tham số của R (K20, mở rộng theo vế, trần 9000) không chỉnh theo các câu này, trừ việc chọn KD trong 4 biến thể trên 13 câu.

## 3. Nhiễu judge trên các câu đổi (sol chấm lại 1 lần, nonce 7, `rejudge.py`)
| | Số điểm được chấm lại | Số điểm J đổi | Δ, lần chấm 1 | Δ, chấm lại | Trung bình 2 lần |
|---|---|---|---|---|---|
| A2, h3+h4 (cả hai nhánh, 117 câu đổi) | 205 | 10 (4,9%) | +0,362 | +0,393 ± 0,145 | +0,378 |
| R, dev5, mẫu 0 (13 câu bật lượt 2, phần J) | 13 | 1 | +0,095 | +0,101 | |
| R, dev5, mẫu 1 | 13 | 2 | +0,114 | +0,114 | |

Kết luận: nhiễu judge trên các câu đổi chỉ ở mức ±0,03 Perf, nhỏ hơn nhiều so với SE theo câu (0,08–0,15). Kết luận của A2 và R không phụ thuộc vào lần chấm.

## 4. Chốt P (0 LLM thêm, trừ phần chấm các câu P giữ trên mẫu của B)
- **Cách làm:**
  - Phát lại đúng 2 mẫu base của B trên dev4 từ cache của B: answer, cited_refs, abstain trùng 173/173, judge trùng 100%.
  - holdout4 dùng mẫu chung.
  - Áp P và P2 lên đúng các mẫu đó.
  - Ghép với bản ghi R của B (`combo.py`, `refs=expand`). Câu không đổi giữ J của base, nên không có lan nhiễu judge.
- **Không có holdout3:** cache sinh của mẫu base holdout3 của B đã mất trong sự cố 13:50, nên không phát lại được.

| dev4 + holdout4, 2 mẫu | ΔPerf ± SE | Phần có đáp án | Phần không có đáp án | Câu đổi (có / không có đáp án) | Tỉ lệ chạy lượt 2 |
|---|---|---|---|---|---|
| P (≥1 claim) | +0,125 ± 0,060 | +0,145 | **−0,021** | 8 / 1 | 0 |
| **P2 (≥2 claim)** | +0,080 ± 0,037 | +0,080 | 0 | 5 / 0 | 0 |
| R (B) | +0,239 ± 0,086 | +0,239 | 0 | 8 / 0 | 10,3% |
| R+P | +0,256 ± 0,095 | +0,277 | −0,021 | 10 / 1 | 10,3% |
| **R+P2** | **+0,258 ± 0,088** | +0,258 | 0 | 9 / 0 | 10,3% |

(Cột cuối của `combo_dev4_h4.json` ghi 3,0% là tỉ lệ câu dùng **câu trả lời** của lượt 2. Tỉ lệ chạy lượt 2 luôn bằng của R, tức 10,3%.)

- **Câu bị lọt khi chỉ cần 1 claim:** cả 2 câu không có đáp án bị P giữ (h2_un_01 ở mẫu của C, cx_un_02 ở mẫu 1 của B) đều có đúng 1 claim. Trong các câu có đáp án được giữ với 1 claim, khoảng 22% là câu không có đáp án.
- **Hai lựa chọn chốt:**
  - Khi có R, P2 thêm khoảng +0,02 và **không lọt câu nào**. Lựa chọn của C: **R+P2**.
  - Khi không có R: P2 (+0,08 ± 0,04) an toàn hơn P (+0,125, nhưng phạt −0,021 do câu lọt; trên holdout5 có ít câu không có đáp án thì mỗi câu lọt mất khoảng 0,08).
- **Biến thể đã thử cho P:** 2 (≥1 claim, ≥2 claim). Chọn ngưỡng 2 trên đúng 2 câu bị lọt, nên đây cũng là một lựa chọn đã soi.

## 5. Ràng buộc cứng [ƯT]
| | Chữ đầu p50 | Δ so với base | wall p50 / p95 | USD/câu | Đạt? |
|---|---|---|---|---|---|
| base (h3+h4) | 2,546 | — | 3,63 / 4,75 | 0,00220 | — |
| A2 (h3+h4) | 2,667 | **+0,121** | 3,78 / 4,88 | 0,00270 | **Không**, vượt base + 0,10 s là 0,02 s |
| R (dev5, số của B) | 2,51 | +0,02 | 3,59 / p95 6,56 | 0,0024 | Đạt |
| P2 | không đổi | 0 | không đổi | không đổi | Đạt |

A2 vượt chủ yếu vì +2,0k token vào trung bình (`a2lat.py`). Chỉ cần A cắt khoảng 300 token ở trung vị là A2 đạt, ví dụ dùng A1 (core) hoặc bản `XREF_CAP 1000` A đã đo.

## 6. Nháp đăng ký trước cho holdout5 (C đề xuất; chốt ở vòng 3)
1. **Cấu hình** (tối đa 2, đóng băng file cfg + sha256 code trước khi mở holdout5):
   - **Base:** M2-A-final, bge-m3, prompt v2.
   - **K1 = base + R + P2.** Không đổi lượt 1. Lượt 2 (K20 + mở rộng theo vế) chỉ chạy khi lượt 1 bị từ chối. Nếu vẫn từ chối, giữ câu trả lời `insufficient` có ≥ 2 claim kiểm được.
   - **K2 = A-lean + R + P2.** A-lean là bản A2 hoặc A1 đạt chữ đầu p50 ≤ base + 0,10 s trên dev5. Bắt buộc đo LLM K2 trên dev5 (2 mẫu) trước khi đóng băng, vì A2 và R cùng chạm vào các câu bị từ chối (h4_md_04, h4_md_11…), nên hai phần lợi không cộng thẳng được.
2. **Cách đo:**
   - Mỗi cấu hình 2 mẫu luna (NONCE 0/1).
   - Judge sol theo lô 6 câu theo thứ tự gold, chấm **toàn bộ file** của từng nhánh.
   - `refs=expand` cho mọi nhánh.
   - Perf theo `H2/protocol.py`.
   - Câu có prompt không đổi lấy từ cache, d = 0.
   - Các câu đổi được sol chấm lại 1 lần (nonce) làm kiểm tra độ bền.
3. **Luật quyết định** (theo BRIEF, kèm điều chỉnh vì so 2 cấu hình):
   - Ki thắng base nếu: ΔPerf(Ki − base) > 2SE, **và** lần chấm lại cũng cho Δ > 0, **và** qua mọi ràng buộc cứng: ≤ 0,003 USD/câu; wall p50 ≤ 5 s, p95 ≤ 10 s; chữ đầu p50 ≤ base + 0,10 s [ƯT].
   - Nếu cả K1 và K2 cùng thắng: so cặp K2 − K1. Nếu |Δ| ≤ 2SE thì chọn cấu hình rẻ hơn và nhanh hơn (dự kiến là K1). Nếu không thì chọn cấu hình có Perf cao hơn.
   - Nếu không cấu hình nào thắng: giữ base, và báo Δ kèm SE (không làm tròn thành "tốt hơn").
   - Không chỉnh gì sau khi mở holdout5. Câu lỗi codex chỉ được chạy lại đúng câu đó, cùng prompt.
4. **Báo cáo bắt buộc:**
   - Perf câu có đáp án và câu không có đáp án.
   - Δ theo nhóm câu.
   - Số câu tốt lên / kém đi.
   - Tỉ lệ chạy lượt 2.
   - Token vào/ra.
   - Ràng buộc [ƯT].
   - Số biến thể đã thử trên dev5 (A: khoảng 10; B: 4 ngữ cảnh lượt 2 + planner; C: v4, v5, P, P2).
5. **Dự báo trước [ƯT], ghi để so sau:**
   - K1: +0,2 đến +0,4, tùy tỉ lệ câu bị từ chối trên holdout5.
   - K2: K1 + (0,05 đến 0,2).
   - Ngưỡng 2SE dự kiến: 0,25–0,3.
   - Khả năng K2 thắng K1 rõ ràng là thấp.

## 7. File (`experiments/D5/C/`, sha256 16 ký tự đầu)
| File | sha256 | Vai trò |
|---|---|---|
| `expand_refs.py` | c85f8cf8f842e29d | `refs=expand` cho file chạy của mọi bên |
| `a2audit.py` | 89a584b8cb4b7f67 | Tách thành phần Δ A2; nhóm đã soi / chưa soi |
| `raudit.py` | c22ee9d1bf686ec8 | Nhóm đã soi / chưa soi cho R |
| `rejudge.py` | 93227b65c0cb6721 | Chấm lại bằng sol trên các câu đổi |
| `combo.py` | 969ba7c764e25855 | Ghép P / P2 / R / R+P / R+P2 |
| `a2lat.py` | b2712aca213c6d68 | Ràng buộc chữ đầu cho A2 |
| `gen.py` | 6b6916de6a8d27c7 | |
| `llm.py` | bb9b0ab211946211 | Thêm `LLM_PRIMARY` và `LLM_CACHE_ONLY` |

Kết quả trong `runs/`:
- `B{base,R}X_s{0,1}_dev5.jsonl`: bản `refs=expand` của file B.
- `Bbase_s{0,1}_dev4`: phát lại mẫu của B.
- `PB_s{0,1}_dev4`: P trên mẫu của B.
- `combo_dev4_h4.json`, `rejudge_A2.json`, `rejudge_R.json`.
- `seed_B.json`: bản sao chỉ đọc của cache B.
