# Debate 5 — câu hỏi phức tạp: cách làm và hướng xử lý

Ngày 2026-12-01. 3 bên A, B, C, Opus 5.5 effort high. Tối đa 3 vòng.

## Mục tiêu (thứ tự ưu tiên do người dùng chốt)
1. **Performance trước**: tăng Perf (rubric 06: `Perf = 10×(0,25A + 0,15B + 0,10R + 0,15U + 0,35J)`), nhất là ở multi_doc / multi_hop / paraphrase.
2. **Sau đó cost và time**: trong các phương án có Perf ngang nhau (|Δ| ≤ 2SE), chọn phương án rẻ và nhanh hơn.
3. **Ràng buộc cứng** (spec §8, [ƯT] theo `experiments/H2/rubric.py`): ≤ 0,003 USD/câu; p50 wall ≤ 5 s, p95 ≤ 10 s; chữ đầu tiên p50 ≤ 2,5 s. Vượt là loại.

Luật chấp nhận khi chấm mù cuối: ứng viên thắng nếu ΔPerf so với baseline > 2SE (paired, 2 mẫu) và qua ràng buộc cứng. Hòa Perf thì xét Total (rubric 06) và cost/time.

## Baseline
M2-A-final (`experiments/H/runs/FROZEN_d4.json` → `M2-A-final`), **embedding bge-m3** (index `data/index/bge-m3/vectors.npy`, câu hỏi qua Ollama `bge-m3`, xem `experiments/H/runs/complex/adaptive.py --base`). holdout4: Perf 8,43, Total 8,11, đủ ngữ cảnh 62/74.

## Đọc trước (bắt buộc)
- `docs/research/10_complex_questions.md` (chẩn đoán mới nhất, M2-AD bị loại và vì sao), `09_embedding_comparison.md`, `08_m4_debate_result.md`, `07_m2_improvement_debate.md`, `06_retrieval_methods_scored.md` (rubric), `05_method_debate_clean.md`.
- `docs/research/debate4/*` (M4: bug XREF nội bộ, bug Điều hiệu lực `special()`; trên holdout3 M4f +0,15±0,33 Perf, hòa).
- Code: `experiments/H/h_core.py`, `experiments/H/vendor/`, `experiments/H/runs/complex/` (diag.py, adaptive.py, ctx_ad.py, analyze.py, score_h4.py), `experiments/H2/` (protocol.py, rubric.py, judge.py, ctxsuff.py).
- Spec sản phẩm: `docs/superpowers/specs/2026-11-30-legalrag-design.md`.

## Dữ liệu
- **dev5 = dev4 + holdout3 + holdout4** (173 + 48 + 80 = 301 câu). Tất cả đã bị nhìn; dùng để thiết kế và đo, biết là có nguy cơ overfit.
- Kết quả có sẵn trên holdout4: `experiments/H/runs/complex/h4base_*`, `h4AD_*` (+ `.judge_sol.json`), `diag_holdout4.json`.
- Chấm quyết định cuối = **bộ đề mù mới holdout5** do một agent khác viết SAU debate. Các bên KHÔNG tự viết bộ đề, không xem holdout5.

## Luật cứng
- TUYỆT ĐỐI không đọc, grep, liệt kê hay tham chiếu `C:\AI\RAG`. Không đọc `docs/research/04_method_debate.md`.
- Không gọi OpenRouter, không tốn tiền. LLM sinh = `gpt-6-luna`, judge = `gpt-6.1-sol`, qua codex (`experiments/H/llm.py`). Tối đa **3 luồng codex song song mỗi bên**.
- Embedding: Ollama local (`http://127.0.0.1:11434`, model `bge-m3`). Cache embedding câu hỏi: mỗi bên dùng **file cache riêng** trong thư mục của mình (cache npz dùng chung đã từng bị hỏng do ghi đồng thời).
- **Không sửa** `experiments/H/`, `experiments/H2/`, `experiments/H/runs/complex/`. Mỗi bên làm trong `C:\LegalRAG\experiments\D5\<A|B|C>\` (copy code nếu cần). Baseline phải tái tạo đúng số baseline trước khi so.
- Không viết code app, không commit git. Python: `C:\LegalRAG\experiments\C\.venv\Scripts\python.exe`, đặt `PYTHONIOENCODING=utf-8`.
- Mỗi con số ghi rõ **[ĐO]** hay **[ƯT]**, kèm SE khi so cặp. Ưu tiên đo 0-LLM (đủ ngữ cảnh, token) trước; chỉ chạy LLM + judge cho ứng viên nghiêm túc.

## Vai trò khởi đầu (được đổi hướng nếu có bằng chứng)
- **A — truy hồi tất định**: chọn văn bản thứ hai (multi_doc), độ sâu Điều cho multi_hop, dẫn chiếu nội bộ / Điều hiệu lực (sửa bug từ debate 4), không thêm lời gọi LLM.
- **B — truy hồi thích ứng dùng LLM**: tách câu hỏi, lượt 2 chỉ khi cần (M2-AD sửa lỗi: không làm dài câu trả lời thường), router; phải chứng minh đáng chi phí.
- **C — sinh câu trả lời + phản biện đo lường**: vì sao câu đủ ngữ cảnh vẫn trả lời thiếu (paraphrase J 0,75 dù 15/16 đủ ngữ cảnh), prompt/verify/từ chối nhầm; đồng thời soi số đo của A và B (overfit dev5, SE, nhiễu judge).

## Vòng
- **Vòng 1**: mỗi bên chẩn đoán + đề xuất + đo trên dev5 → `docs/research/debate5/<X>_round1.md`.
- **Vòng 2**: đọc file vòng 1 của 2 bên kia, phản biện có số liệu, gộp/cải tiến → `<X>_round2.md`.
- **Vòng 3**: hội tụ: tối đa 2 cấu hình đóng băng (file cfg + sha256 code) để chấm trên holdout5, kèm luật quyết định đăng ký trước → `<X>_round3.md`.

## Ghi kết quả
Mọi kết quả đo (kể cả phương án bị loại) phải được thêm 1 dòng vào `C:\LegalRAG\docsesearch\RESULTS_LOG.md` (ngày, thí nghiệm, số chính [ĐO]/[ƯT], nguồn). Người dùng dùng file này cho CV.

## Vòng 2 (điều phối chốt 2026-12-01 sau vòng 1)
Vòng 1 cho 3 ứng viên gần như độc lập: **A2** (truy hồi tất định, Δ +0,36 ± 0,15 trên h3+h4, 1 mẫu), **P** của C (chỉ từ chối khi 0 trích dẫn hợp lệ, Δ +0,24 ± 0,11 holdout4), **R** của B (lượt 2 khi LLM từ chối, Δ +0,27 ± 0,08 dev5). Vòng 2 = đo **tổ hợp** và chuẩn hoá cách đo.

Luật đo thống nhất (bắt buộc từ vòng 2):
1. R (recall) tính bằng cách ghi `refs=expand` của C (văn bản đọc nguyên văn được tách thành Điều). Báo cả số cũ để đối chiếu.
2. So cặp 2 mẫu luna, judge sol 1 lần; chỉ gọi LLM cho câu có ngữ cảnh/prompt đổi (câu không đổi tính Δ=0).
3. Báo riêng: Perf câu có đáp án / câu không có đáp án; nhóm câu đã dẫn tới thay đổi (đã soi) và nhóm còn lại; số biến thể đã thử.
4. **Ràng buộc chữ đầu tiên**: mô hình độ trễ là [ƯT] và base đã sát/vượt 2,5 s, nên vòng 2–3 dùng ràng buộc **tương đối: chữ đầu p50 ≤ base + 0,10 s [ƯT]**; ngưỡng tuyệt đối 2,5 s sẽ kiểm bằng số đo thật ở spike Cloudflare (GĐ1). Các ràng buộc khác giữ nguyên (≤ 0,003 USD/câu, p50 ≤ 5 s, p95 ≤ 10 s).
5. Quota codex có hạn: không chạy lại cái đã có trong cache; tối đa 3 luồng mỗi bên.
6. Cache LLM của `experiments/H/llm_cache.json` đã được điều phối khôi phục (bản hỏng: `llm_cache.json.corrupt_1350`). Không bên nào ghi vào cache của H/H2.

## Vòng 3 (điều phối mở 2026-12-01) — hội tụ và đóng băng
Kết quả vòng 2: base+P2+R dev5 +0,285 ± 0,085, qua mọi ràng buộc. A2/A3: lợi gần như chỉ ở câu đã soi (101 câu chưa soi −0,02/câu); A2+P2+R h34 +0,568 ± 0,196 nhưng vượt chữ đầu (+0,19 s) và trần 0,003 USD.
Mục tiêu vòng 3: **tối đa 2 cấu hình đóng băng** + **một** file đăng ký trước chung, rồi điều phối chạy holdout5 đúng 1 lần.
- **K1 = base + P2 + R** (bắt buộc).
- **K2 = A3 + P2 + R** chỉ khi (a) đo LLM 2 mẫu trên dev5 và (b) qua ràng buộc cứng sau khi cộng R (chữ đầu ≤ base + 0,10 s, ≤ 0,003 USD, p95 ≤ 10 s). Không qua thì chỉ chấm K1.
- Phân việc: **B** viết runner chung `experiments/D5/final/run_final.py` chạy được base/K1/K2 trên một set (từ chối `holdout5` nếu không có cờ `--final`; ghi sha256 code + cfg vào `FROZEN_d5.json`). **A** đo K2 trên dev5 bằng runner đó (hoặc chứng minh khớp), báo ràng buộc. **C** viết `docs/research/debate5/PREREG_holdout5.md` (cấu hình, hash, luật thắng, số mẫu, chấm lại, báo cáo riêng có/không đáp án, ràng buộc) và kiểm runner tái tạo đúng số vòng 2 trên dev5 trước khi đóng băng.
- Không ai mở holdout5. Mỗi bên viết `<X>_round3.md` ngắn, ghi RESULTS_LOG, ghi rõ CONVERGED hoặc điểm còn bất đồng.
