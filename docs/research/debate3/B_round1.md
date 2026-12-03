# Debate 3, vòng 1: bên B (phản biện M2 "hybrid đa tầng")

Ngày: 2026-11-29. Không đọc `C:\AI\RAG`, không đọc `04_method_debate.md`. Không gọi OpenRouter (0 USD). Code: `C:\LegalRAG\experiments\H2\` (copy của `experiments\H` lúc 22:42, không sửa H).
Ký hiệu: **[ĐO]** = chạy thật; **[ƯT]** = ước tính (rubric 06 §2.2–2.3); **[ƯT-proxy]** = đo bằng một đại lượng thay thế.
LLM sinh: `gpt-6-luna` qua codex. Judge: **`gpt-6.1-sol`** (khác model sinh) cho mọi số trong file này, trừ khi ghi "luna".

**Minh bạch:** ngoài điểm tổng, tôi đã thấy điểm holdout **theo nhóm** (`by_cat`, số gộp, không phải từng câu) trong `experiments/H/runs/rubric_*.json` của 06 khi đọc code. Không có thay đổi nào dưới đây dựa vào số đó. Tôi không mở lỗi từng câu holdout.

## 1. Kiểm toán M2 và rubric (nghiêm trọng nhất trước)

### K1. Holdout không còn "mù", và M2 được chọn nhờ holdout
- 06 §6.3 mục 5 và §9 đã đọc lỗi **từng câu holdout**: ho_md_01/05/06, ho_mh_01, ho_un_04, ho_ta_02/05, ho_pp_04, ho_vr_01..03. Từ đó 06 đề xuất sửa: cổng tỉnh "mọi tỉnh", slice dòng bảng, neo "Cửa Hội", nhãn phụ lục.
- Hệ quả: mọi cải tiến ở debate 3 nhắm vào các nhóm này (bảng/phụ lục, multi_doc, cổng tỉnh, unanswerable) đều đã "nhìn thấy" holdout. Điểm holdout sau các sửa đó **không còn là ước lượng không chệch**.
- 06 chọn M2 thay M1 bằng holdout (7,92 so với 7,79), trong khi trên dev M1 thắng (8,88 so với 8,62). Chênh lệch 0,13 còn nhỏ hơn ngưỡng "hòa" 0,15 mà chính 06 §7 đặt ra. Dùng holdout để **chọn** phương pháp cũng là dùng holdout.
- **Đề nghị:** hạ `holdout_blind` thành "dev2". Viết **holdout2 mới** (30–40 câu, ≥10 câu unanswerable) do một agent chưa xem code và chưa xem lỗi. Chỉ holdout2 mới được dùng để kết luận "≥8".

### K2. Ngưỡng 8 nằm trong nhiễu đo [ĐO]
Không đổi phương pháp mà chỉ đổi cách đo, điểm vẫn dịch chuyển cỡ khoảng cách tới ngưỡng:

| Nguồn nhiễu | Thí nghiệm | Ảnh hưởng |
|---|---|---|
| Judge | Chấm lại r3 bằng sol thay luna | M2 holdout **7,92 → 8,00** (Perf 8,22 → 8,39). M1 dev 8,88 → 8,92. Trên dev, **thứ hạng J đảo chiều**: luna cho M2 0,926 > M1 0,905, còn sol cho M1 0,932 > M2 0,916. Hai judge lệch nhau 9/95 câu (M1) và 10/95 câu (M2). |
| Lấy mẫu LLM | Chạy lại M2 r3 dev với prompt + "\n" (NONCE=1, cùng ngữ cảnh) | Perf 9,27 → 9,38, Total 8,60 → 8,64. 6/95 câu đổi J, 3/95 câu đổi A. Độ lệch chuẩn của hiệu từng câu: J 0,15, A 0,12. Suy ra SE của hiệu trung bình khoảng 0,016 (J) và 0,012 (A). |
| `t_det` đo khi máy bận | Cùng code, cùng output (cache), chạy lúc máy đang chạy gemma4 | `t_det` p50 **36 ms vs 223 ms**. Time 7,94 → 7,68, Total −0,06. 06 §4 có ghi rủi ro này, nhưng không sửa. |
| Unanswerable | 4 câu ở dev, 4 câu ở holdout | 1 câu = 0,094 Total. Riêng ho_un_04 đã đủ quyết định đạt hay không đạt 8. |
| Token = ký tự/3 | Đếm bằng tokenizer Gemma (`gemma4` qua Ollama, `prompt_eval_count`) trên 12 prompt M2 dev, mỗi prompt 4000 ký tự | **2,84 ký tự/token** [ƯT-proxy], tức số token bị ước thấp khoảng 6%. Cost −0,16, Total −0,04, áp dụng đều cho mọi phương pháp. Gemma 3 dùng chung tokenizer với Gemini 2.0 (arXiv 2503.19786). Tokenizer của flash-lite không công bố, nên đây chỉ là proxy. |

**Kết luận:** với n=30 holdout và 1 mẫu/cấu hình, mọi ΔTotal < khoảng 0,15 đều **không phân xử được**. "M2 đạt 8,00 với judge sol" và "M2 7,92 với judge luna" là cùng một hệ thống.

### K3. Judge tự chấm
Luna chấm luna (06 §2.1). Self-preference của LLM judge là hiện tượng đã được ghi nhận (Panickssery et al., arXiv 2404.13076). Ở đây đo được: đổi sang sol thì lệch khoảng 10% câu và đảo thứ hạng J giữa M1 và M2 trên dev. Từ vòng này nên cố định judge = sol cho mọi bên. H của bên A cũng đã chuyển sang sol (`H_JUDGE`).

### K4. R@10 không đo phần "hybrid" của M2
`retrieved_refs` đặt `units[:10]` (xếp hạng dense) lên trước, rồi mới tới các khối. Với `UNITS=dense`, top-10 của M1 và M2 gần như trùng nhau: holdout R 0,914 = 0,914, dev 0,961 so với 0,965. Như vậy 10% trọng số Perf **không đo** phần hợp nhất BM25 cấp văn bản và phần slice, tức đúng thứ làm nên M2. Nên đổi R thành recall trên các khối ngữ cảnh thực sự đưa vào LLM, có giới hạn token.

### K5. Bug thật trong M2/verify2, đo trên dev
1. **Nhãn trích dẫn chọn sai node.** `verify2` lấy node **đầu tiên trong cả cây** chứa đoạn quote thứ nhất, và bỏ qua khối mà LLM thực sự trích.
   - Trên dev có 17 claim mơ hồ (quote xuất hiện ở ≥2 Điều).
   - Gán sai thật: cx_mh_04 (khối Điều 38 bị gán Điều 37), valid_011 (Điều 3 bị gán Điều 1).
   - Các cụm lặp như "có hiệu lực kể từ ngày …" xuất hiện ở hàng chục chú thích VBHN.
2. **Kiểm quote phân biệt hoa/thường.** Ở nodoc_038, câu trả lời đúng (J sau khi sửa = 2) nhưng bị từ chối vì quote viết "đối với…" còn văn bản ghi "c) Đối với…".
3. **Ngữ cảnh lặp.** 9,4% ký tự prompt M2 dev là khối nằm trọn trong một khối khác (75/99 câu). Ví dụ nodoc_038 có Điều 5 ba lần: một khối unit và hai slice được scale-up ra cả Điều.

### K6. Cost/Time có công bằng không
- **Cost** chủ yếu do token vào: M2 dev trung bình 0,00182 USD vào so với 0,00030 USD ra. Phần chênh 0,0005 USD/câu giữa M1 và M2 là thật theo giả định giá. Thang log2 đối xử đều với mọi phương pháp.
- **Time:** hằng số 1,8 s và token ra (của luna, không phải flash-lite) chiếm phần lớn. Token vào ở p50 chỉ đóng góp 0,47 s. 1,5k token thừa của M2 chỉ tốn khoảng 0,11 s [ƯT].
  - Vì vậy Time **ít phân biệt phương pháp** mà nhạy với nhiễu `t_det` (K2).
  - Nó cũng nhạy với độ dài output của luna, một model không phải model prod.
- `t_embed` 0,15 s vẫn là giả định (06 §9 đã nêu).
- Phạt ingest = 0 cho M2 là hợp lý, vì index slice/FTS là tăng dần.

### K7. Lỗi M2 r3 trên dev theo nhóm (13 câu có A<1 hoặc bị từ chối)

| Nhóm | Câu | Bản chất |
|---|---|---|
| Quy ước "Điều hiệu lực" | valid_006, cx_md_02, cx_md_05 | Gold đòi Điều hiệu lực, còn thiết kế để Điều này ở `support_refs`. Gộp `support_refs` vào chỉ tăng A thêm 0,013, nên đây là quyết định quy ước, không phải lỗi retrieval. |
| Multi-doc trích thiếu | cx_md_01, cx_md_04, cx_md_06 | Đã lấy đủ văn bản (R=1 ở md_01/04), nhưng LLM chỉ trích một phần Điều 1/Điều 2. |
| Từ chối nhầm | nodoc_013 (LLM `insufficient` dù đã trích đúng câu dẫn chiếu), nodoc_016 (s1 0,385 < 0,40), nodoc_038 (bug hoa/thường, K5.2) | Cổng tất định và cờ `insufficient` |
| Sai Điều/Khoản | nodoc_035 (trích mẫu phiếu ở phụ lục, gán Điều 1 thay vì Điều 3), valid_020, cx_vr_02 | Nhãn và độ phủ claim |

Không có lỗi nào do **retrieval trượt văn bản**: R@10 = 1 ở 10/13 câu. Điểm yếu của M2 trên dev nằm ở **khâu sau retrieval** (gán nhãn, kiểm quote, chính sách từ chối), không nằm ở tầng hybrid.

## 2. Cải tiến khác hướng bên A (bên A đang cắt ngân sách token: UNIT_CAP/SHORT/SLICE_CAP…)

Cấu hình đối chứng: M2 r3, judge sol, `t_det` đo đơn luồng khi máy rảnh (tag `*q`). Mọi số dev và holdout dưới đây là **[ĐO]** (Perf, `t_det`, token), còn Cost/Time là **[ƯT]** theo rubric 06.

| Tag | Thay đổi | Tập | A | B | từ chối nhầm | J | Perf | Cost | Time | **Total** |
|---|---|---|---|---|---|---|---|---|---|---|
| e06r3q | M2 r3 (đối chứng) | dev | 0,925 | 0,877 | 0,032 | 0,916 | 9,27 | 7,91 | 7,94 | **8,60** |
| e06r3n1 | đối chứng, lấy mẫu lại (nhiễu) | dev | 0,933 | 0,889 | 0,021 | 0,932 | 9,38 | 7,91 | 7,88* | 8,64 |
| **e06b1v3q** | **B1: verify v3** | dev | 0,935 | 0,891 | 0,021 | 0,926 | **9,37** | 7,91 | 7,96 | **8,65** |
| e06b1 | B1 + dedup ngữ cảnh | dev | 0,896 | 0,862 | 0,063 | 0,889 | 9,06 | 8,14 | 7,86* | 8,53 |
| e06b2q | B1 + B2 retry khi insufficient | dev | 0,935 | 0,891 | 0,021 | 0,926 | 9,37 | 7,83 | 7,79 | 8,59 |
| e06r3q | đối chứng | **holdout** | | | | | 8,39 | 7,74 | 7,57 | **8,02** |
| **e06b1v3q** | **B1: verify v3** | **holdout (1 lần)** | | | | | 8,42 | 7,74 | 7,57 | **8,04** |

\* `t_det` đo trong lúc máy bận.

### B1. Verify v3: nhãn theo khối được trích + đủ đoạn quote + không phân biệt hoa/thường (ĐÃ CÀI, ĐO)
`h_core.py`: `pick_node`, `orig_case`, `VERIFY="v3"`; self-check nằm trong `test_h.py`.
- **Cách làm:** node ứng viên phải chứa **mọi** đoạn quote theo đúng thứ tự (không phân biệt hoa/thường). Khi có nhiều ứng viên, ưu tiên theo thứ tự: (1) node có cùng Điều với khối LLM trích; (2) node có phần đầu nằm trong khối đó; (3) node đầu tiên, tức hành vi v2.
- **Dev:** chỉ 3 câu thay đổi, và cả ba đều tốt lên.
  - nodoc_038: A 0 → 1.
  - cx_mh_04: B 0,67 → 1.
  - valid_011: nhãn đúng hơn, nhưng điểm không đổi.
- Vì output LLM **giữ nguyên** (cache), đây là hiệu cặp tất định, không phải nhiễu lấy mẫu. Perf +0,10, Total +0,05.
- 0 token thêm, 0 lời gọi LLM thêm.
- **Holdout (chạy 1 lần, chỉ đọc tổng):** Total 8,02 → 8,04, Perf 8,39 → 8,42.
- Hướng này khớp với kết luận của 2509.21557: chất lượng attribution phụ thuộc vào việc định vị đúng nguồn. VeriCite (2510.11394) cũng kiểm bằng chứng trước khi gắn trích dẫn.

### B2. Giao thức đo chống nhiễu + holdout2 (ĐỀ XUẤT, quan trọng hơn mọi tinh chỉnh)
1. Cố định judge = sol.
2. So sánh hai cấu hình bằng **hiệu cặp từng câu** kèm SE (Miller, arXiv 2411.00640), không bằng điểm tổng.
3. Với thay đổi làm đổi prompt, chạy ≥2 mẫu (NONCE 0/1) rồi lấy trung bình.
4. `t_det` đo một luồng, riêng biệt, khi máy rảnh.
5. Viết holdout2 mù (K1), nâng số câu unanswerable lên ≥10.
6. R đo trên các khối đưa vào LLM (K4).

### B3. Cổng s1 theo đồng thuận lexical–dense (ĐỀ XUẤT, chưa cài)
- **Ý tưởng:** không từ chối cứng vì s1 < S1_HARD khi BM25 top-1 văn bản **trùng** dense top-1 (nodoc_016: s1 0,385, đúng văn bản).
- **Rủi ro:** mới dựa trên 1 câu dev, dễ overfit. Cần kiểm trên 4 câu unanswerable của dev trước khi cài.
- **Nguồn:** Sufficient Context (arXiv 2411.06037) cho thấy tín hiệu "đủ ngữ cảnh" nên được tách khỏi quyết định từ chối của chính LLM sinh.

### Đã thử và bác bỏ (ghi lại để bên A khỏi lặp)
- **Dedup ngữ cảnh lossless** (bỏ khối nằm trọn trong khối khác):
  - Token vào −9,4% dev / −7,4% holdout (tổng hợp).
  - Cost +0,23, nhưng 4 câu có đáp án chuyển sang từ chối (LLM đặt `insufficient=true` dù câu trả lời gần đúng). Perf −0,31, Total 8,53.
  - Không thông tin nào bị xóa, nên tôi cho rằng nguyên nhân là cờ `insufficient` không ổn định cộng với vị trí khối thay đổi. Với n=1 mẫu thì chưa tách được khỏi nhiễu lấy mẫu. **Không khuyến nghị** khi chưa có ≥2 mẫu.
  - Đây cũng là cảnh báo cho hướng cắt token của bên A: đổi prompt làm đổi các cờ `insufficient`, nên cần đo nhiều mẫu.
- **Retry 1 lần khi `insufficient`/không có quote hợp lệ** (B2 cũ):
  - Trên dev chỉ kích hoạt ở 3 câu (nodoc_013, cx_un_02, cx_un_04) và không cứu được câu nào. Hai câu unanswerable vẫn bị từ chối đúng.
  - Tốn thêm lời gọi, Total −0,06 → bác bỏ.

## 3. Tóm tắt cho bên A / orchestrator
1. Holdout cũ đã nhiễm vì đã đọc lỗi từng câu ở 06, và nó đã được dùng để chọn M2 → cần holdout2.
2. "≥8" là ngưỡng nằm trong nhiễu: chỉ đổi judge luna → sol, M2 r3 holdout đã từ 7,92 lên 8,00/8,02 mà không đổi gì ở hệ thống. Judge sol còn đảo thứ hạng M1/M2 trên dev.
3. Điểm yếu thật của M2 nằm sau retrieval: nhãn, kiểm quote, cờ `insufficient`. Tầng hybrid không gây lỗi nào trên dev.
4. Sửa nhãn và quote (B1) cho dev +0,05 Total với 0 chi phí, holdout +0,02.

## 4. File (`C:\LegalRAG\experiments\H2\`)

| File | Vai trò |
|---|---|
| `h_core.py` | H r3, thêm `NONCE` (lấy mẫu lại), `VERIFY="v3"` (`pick_node`/`orig_case`), `DEDUP` (`dedup_blocks`), `RETRY_INSUFF` |
| `judge.py`, `llm.py`, `rubric.py` | Bản copy từ H, judge = sol (`.judge_sol.json`). `llm.py` dùng thư mục làm việc riêng |
| `audit.py` | Đo khối lặp và claim có nhãn mơ hồ trên dev (0 LLM) |
| `tokcount.py` | Đo ký tự/token bằng tokenizer Gemma qua Ollama (proxy) |
| `test_h.py` | Self-check, gồm cả B1/dedup |
| `runs/` | `e06r3*`, `e06r3n1`, `e06b1v3(q)`, `e06b1`, `e06b2(q)`, `tokcount.txt`, `rubric_*.json` |

Tái lập B1 (chạy từ `experiments\H2`):
```
set PYTHONDONTWRITEBYTECODE=1
..\C\.venv\Scripts\python.exe h_core.py --method M2 --set dev --tag e06b1v3q --workers 1 --cfg "{\"EMB\":\"06b\",\"S1_HARD\":0.40,\"S1_LOW\":0.57,\"VERIFY\":\"v3\",\"PARSE\":\"v2\",\"QUOTE\":\"v2\",\"UNITS\":\"dense\"}"
..\C\.venv\Scripts\python.exe judge.py runs\e06b1v3q_M2_dev.jsonl
..\C\.venv\Scripts\python.exe rubric.py e06r3q e06b1v3q
```

## Nguồn
- LLM judge tự ưu tiên output của mình: Panickssery, Bowman, Feng, arXiv 2404.13076 — https://arxiv.org/abs/2404.13076
- Error bars / hiệu cặp cho eval LLM: Miller, arXiv 2411.00640 — https://arxiv.org/abs/2411.00640
- Sufficient Context (tách tín hiệu đủ ngữ cảnh khỏi quyết định từ chối): arXiv 2411.06037 — https://arxiv.org/abs/2411.06037
- Generation-time vs post-hoc citation (attribution phụ thuộc định vị nguồn): arXiv 2509.21557 — https://arxiv.org/abs/2509.21557
- VeriCite (kiểm bằng chứng trước khi gắn trích dẫn): arXiv 2510.11394 — https://arxiv.org/abs/2510.11394
- Gemma 3 Technical Report (tokenizer chung với Gemini 2.0, dùng làm proxy): arXiv 2503.19786 — https://arxiv.org/abs/2503.19786
- Rubric, số liệu r3 gốc: `docs/research/06_retrieval_methods_scored.md`
