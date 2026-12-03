# Debate 5 — Bên B, vòng 1: truy hồi thích ứng dùng LLM

Ngày 2026-12-01. Embedding bge-m3 (Ollama local, cache riêng `experiments/D5/B/qemb_bge_B.npz`). LLM sinh gpt-6-luna, judge gpt-6.1-sol, cả hai qua codex, 0 USD, ≤3 luồng. Code và kết quả: `C:\LegalRAG\experiments\D5\B\`.
Nhãn: **[ĐO]** = đo thật; **[ƯT]** = tính theo mô hình chi phí/độ trễ của rubric 06 (`experiments/H2/rubric.py`: token = ký tự/3, `wall = 1,80 + 0,0737·in_k + 5,59·out_k` s, embed 0,15 s, Vectorize 0,05 s).
So cặp: `experiments/H2/protocol.py` (2 mẫu NONCE 0/1, ΔPerf ± SE theo câu). Judge chấm riêng từng tập con (dev4, holdout3, holdout4) để nhóm batch giống lần chấm gốc, rồi gộp thành dev5.

## Tóm tắt
- **Baseline tái tạo đúng.** holdout4: câu trả lời, trích dẫn và điểm judge trùng 100% với `h4base_*` → Perf 8,43 [ĐO]. dev5 (301 câu): **Perf 8,73**, đủ ngữ cảnh 247/277 [ĐO].
- **Ứng viên R (cứu câu bị LLM từ chối):** lượt 1 giữ nguyên prompt base. Chỉ khi LLM trả `insufficient` hoặc không có trích dẫn hợp lệ thì chạy lượt 2: ngữ cảnh K20 + mở rộng theo vế câu hỏi, không thêm lời gọi viết truy vấn. Trên dev5: **ΔPerf +0,27 ± 0,08 (>3SE)** [ĐO]. Lượt 2 chạy ở 10,6% số câu; qua mọi ràng buộc cứng trừ ngưỡng chữ đầu tiên. Ngưỡng này baseline cũng đã chạm sẵn (2,49 s → 2,51 s [ƯT]; xem §3).
- **Planner LLM (tách câu/hỏi phần thiếu) bị loại ngay ở bước 0-LLM.** Nó bật ở 38% số câu nhưng chỉ làm đủ thêm 3 câu. Bản mạnh hơn (PK) làm đủ thêm 8 câu nhưng vượt trần 0,003 USD [ƯT].

## 1. Chẩn đoán (0-LLM + base)
dev5 có 277 câu có đáp án; 30 câu thiếu ngữ cảnh (multi_doc 10, multi_hop 10, các nhóm khác 10) [ĐO, `runs/ctx0_dev5.json`].

| Ngữ cảnh (dev5, 277 câu có đáp án) | Đủ ngữ cảnh | Token vào TB |
|---|---|---|
| base | 247 | 7,0k |
| base + mở rộng theo vế (`subquestions`) | 251 | 7,6k |
| K20 | 262 | 13,5k |

Lỗi M2-AD (doc 10) nằm ở **cách bật lượt 2**: trường `need` làm thay đổi mọi câu trả lời, và lượt 2 chạy ở 12% số câu. Muốn tách được tín hiệu thì lượt 1 phải **giống hệt base**. Khi đó mọi chênh lệch Perf chỉ đến từ các câu bật lượt 2, và SE nhỏ đi nhiều.

Base trả lời rất tự tin dù thiếu ngữ cảnh. Trong 12 câu thiếu ngữ cảnh ở holdout4, chỉ 4 câu bị LLM từ chối; 8 câu còn lại vẫn trả lời bình thường, không có câu rào đón nào để bắt bằng regex [ĐO]. Vì vậy chỉ có **từ chối** là tín hiệu "thiếu" dùng được mà không phải đổi prompt.

Trên dev5, LLM từ chối 32 câu ở cả 2 mẫu [ĐO, `runs/rescue0_base.json`]:
- 13 câu có đáp án: 11 câu thiếu ngữ cảnh, 2 câu đủ nhưng vẫn bị từ chối nhầm.
- 19 câu không có đáp án.
- Ngữ cảnh lượt 2 làm đủ: base 2/13 → D 4 → K20 7 → **K20 + vế (KD) 8/13**.

## 2. Ứng viên đã đo
| | R (rescue) | P (planner) | PK (planner + K20) |
|---|---|---|---|
| Bật khi | LLM lượt 1 từ chối | planner (luna, chỉ thấy tiêu đề văn bản/Điều, ~570 token vào) trả truy vấn | như P |
| Tỉ lệ bật, dev5 | 32/301 (10,6%) [ĐO] | 115/301 (38%), trong đó 16/24 câu không có đáp án [ĐO] | 115/301 |
| Đủ ngữ cảnh (277) | 247 → 253 [ĐO] | 247 → 250 [ĐO] | 247 → 255 [ĐO] |
| Lời gọi LLM thêm | +1 gen trên câu bật | +1 planner mỗi câu, chạy song song với gen; gen trên câu bật | như P, lượt 2 ~15k token |
| Kết luận | **đo LLM + judge** | loại: precision 3/115 | loại: USD ≈ 0,0032–0,0039/câu > 0,003 [ƯT] |

Script: `cand.py` (R/P/PR, chạy hậu kỳ trên bản ghi base, nên câu không bật giữ nguyên bản ghi base), `plan.py` (planner + đủ ngữ cảnh), `rescue0.py`, `ctx0.py`.

## 3. Kết quả R (LLM + judge sol, 2 mẫu) — `runs/score_base_R.json`
| Tập | Perf base | Perf R | ΔPerf ± SE | Kết luận | ΔTotal ± SE |
|---|---|---|---|---|---|
| **dev5** (301) | 8,73 | 9,00 | **+0,27 ± 0,08** | tốt hơn | −0,11 ± 0,04 |
| dev4 (173) | 8,79 | 8,92 | +0,12 ± 0,07 | hòa | −0,14 ± 0,04 |
| holdout3 (48) | 9,01 | 9,41 | +0,39 ± 0,27 | hòa | 0,00 ± 0,14 |
| holdout4 (80) | 8,43 | 8,94 | +0,52 ± 0,22 | tốt hơn | −0,06 ± 0,11 |

Perf và Δ là [ĐO]. Cost/Time trong Total là [ƯT].

Tách nguồn của ΔPerf dev5 [ĐO]:
- **+0,263 đến từ các câu bật lượt 2.**
- +0,006 là nhiễu judge: 2 câu không bật nằm chung batch với câu đổi nên bị chấm lại.

Từng câu:
- Có đáp án: 10/13 câu được cứu.
  - J 0→2 ở cả 2 mẫu: h2_md_06, h2_mh_05, h3_md_10, h3_pa_05, h4_sg_11, h4_mh_11, h4_md_04.
  - J 0→1: h4_md_11.
  - Cứu ở 1/2 mẫu: h4_pa_09, nodoc_013.
  - Vẫn từ chối: ho_ta_02, ho_ta_05 (phụ lục bảng), h2_pa_10.
- **19/19 câu không có đáp án vẫn từ chối ở cả 2 mẫu**, nên không mất điểm U.
- Theo nhóm, số câu được cứu: multi_doc 4, multi_hop 2, paraphrase 2, single 1, không số hiệu 1.

Ràng buộc cứng (trung bình 2 mẫu, dev5) [ƯT]:
| | USD/câu | wall p50 | p90 | p95 | chữ đầu p50 |
|---|---|---|---|---|---|
| Ngưỡng | ≤ 0,003 | ≤ 5 s | — | ≤ 10 s | ≤ 2,5 s |
| base | 0,0020 | 3,46 | 4,33 | 4,54 | **2,49** |
| R | 0,0024 | 3,59 | 5,21 | 6,56 | **2,51** |

Lượt 2 vào trung bình 14,1k token, trung vị 12,2k, tối đa 35k [ĐO].

**Chữ đầu tiên p50 nằm sát ngưỡng ngay ở base**: holdout4 base là 2,56 s; dev5 base 2,49 s. R chỉ cộng thêm khoảng +0,02 s. Đây là vấn đề của mô hình độ trễ, không riêng R. Đề nghị điều phối chốt cách áp ngưỡng này: tuyệt đối, hay "không tệ hơn base quá ε". Cách tính trong `bscore.constraints`: với câu chạy lượt 2, chữ đầu tiên tính từ token đầu của lượt 2 (cách tính bảo thủ).

## 4. Vì sao R đáng chi phí (và rủi ro)
- **Chi phí:**
  - Thêm 1 lời gọi chỉ trên khoảng 10% số câu, và không có lời gọi viết truy vấn.
  - Mức tăng là +0,0004 USD/câu và p95 tăng +2 s [ƯT].
  - Total giảm 0,11 vì Cost/Time. Theo luật BRIEF, Perf được ưu tiên, còn Total chỉ dùng khi hòa Perf.
- **Không có tham số mới để tune:**
  - K20 lấy từ doc 09.
  - Mở rộng theo vế là `adaptive.expand`/`subquestions` có sẵn, cap 9000 đặt trước.
  - Trigger là cờ có sẵn trong base.
  - Vì vậy rủi ro overfit dev5 thấp hơn các luật chọn ngưỡng.
- **Rủi ro cho holdout5:**
  - Lợi ích tỉ lệ với tần suất LLM từ chối câu có đáp án: 13/277 = 4,7% ở dev5.
  - Nếu holdout5 ít câu như vậy, Δ nhỏ đi. Ví dụ 80 câu với 3–4 câu cứu được thì Δ ≈ +0,3–0,4, SE ≈ 0,2 [ƯT].
  - Câu không có đáp án có ngữ cảnh K20 rất dài (tối đa 35k token) mà vẫn từ chối đúng. Tuy vậy, mẫu chỉ có 19 câu.

## 5. Đề xuất cho vòng 2
1. **R làm ứng viên chính của B.** Hai việc cần làm thêm:
   - Đặt trần token lượt 2 (ví dụ 16k) để hạ p95 và chi phí; đo lại 0-LLM xem có mất câu nào được cứu không.
   - Chạy mẫu thứ 3 nếu kịp.
2. **Ghép R với cải tiến tất định của A**, ví dụ chọn văn bản thứ hai cho lượt 1. Hai hướng gần như trực giao: A sửa câu trả lời sai mà vẫn tự tin, R sửa câu bị từ chối.
3. **Không** dùng planner/tách câu bằng LLM cho mọi câu: precision thấp, và nếu đủ mạnh thì vượt trần chi phí.

## Sự cố và hạn chế
- **Lúc 13:50 máy bị sập khi đang ghi file.**
  - `experiments/H/llm_cache.json` bị hỏng: toàn byte NUL. B không ghi vào file này; B chỉ dùng bản sao riêng. **Điều phối cần biết.**
  - Cache LLM riêng của B cũng hỏng. B đã dựng lại từ `H2/llm_cache.json` và thêm fsync + bản `.bak` (`D5/B/llm.py`).
  - Hệ quả: cache câu trả lời sinh ra của base dev4/holdout3 bị mất. Vì vậy R được chạy dưới dạng **hậu kỳ trên bản ghi base**: câu không bật giữ nguyên bản ghi base từng byte.
- Planner chỉ chạy 1 mẫu (NONCE 0). Trong P/PK, P chưa chạy LLM sinh.
- dev5 đã bị nhìn từ trước, n nhỏ theo nhóm. Cost/Time là [ƯT]. Chưa đo trên Cloudflare.

sha256 code: run.py 635f05fd…, cand.py 967ee67b…, common.py 1cead596…, bscore.py b429778c…, llm.py 00be4f3f…, plan.py 97cfc584…

## Nguồn
- Adaptive-RAG: https://arxiv.org/abs/2403.14403 · Self-RAG (tự phản ánh, truy hồi khi cần): https://arxiv.org/abs/2310.11511 · FLARE: https://arxiv.org/abs/2305.06983 · CRAG (corrective retrieval khi đánh giá ngữ cảnh kém): https://arxiv.org/abs/2401.15884
- Paired SE: Miller, https://arxiv.org/abs/2411.00640
