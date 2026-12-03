# Debate 4, vòng 1: bên B (phản biện M4 và hướng thay thế)

Ngày: 2026-11-30.

**Phạm vi và ràng buộc**
- Không gọi LLM/codex, không dùng OpenRouter. Embedding câu hỏi con chạy bằng qwen3-0.6b qua Ollama local.
- Không đọc `C:\AI\RAG` và `04_method_debate.md`. **Chưa mở `holdout3_blind.jsonl`**: `ctxsuff.py` có assert từ chối tập này.
- Code ở `C:\LegalRAG\experiments\H2\`. Code H của bên A chỉ được đọc và gọi (`--code H`), không sửa.
- Mọi số trong file là **[ĐO]**: độ đủ ngữ cảnh và token prompt (ký tự/3). Cost/Time không tính ở vòng này.

## a) Thước đo chung 0-LLM

| Bước | Lệnh | Mô tả |
|---|---|---|
| Đo | `ctxsuff.py --set dev4 --cfg <json> --out runs\ctx_X.json [--code <thư mục h_core>]` | Với mỗi câu ghi: đủ ngữ cảnh hay không (mọi đoạn `source_excerpt`, tách theo " \| " và "..."/"…", ≥8 ký tự, so dạng flat), đoạn thiếu, token của **toàn bộ prompt** (ký tự/3), văn bản được chọn, cổng. |
| So | `protocol.py --ctx-base A.json --ctx-cand B.json` | So cặp trên toàn tập và theo nhóm: đủ ngữ cảnh base→cand, danh sách câu được/mất, SE của hiệu 0/1, độ phủ đoạn, token trung bình/p90. |

- **Một hàm đo cho cả hai codebase.** Đo M2-A-final bằng code H2 và bằng code H (`--code H`) ra **giống hệt**: 145/161, token 6014/10209, 0 câu lệch.
- Riêng code H2 tái lập đúng prompt M2-A-final của A: 96/96 độ dài prompt trùng với `e06eqchk`.
- Độ đủ ngữ cảnh khớp số của A (145 và 153). Token của tôi cao hơn của A khoảng 100 vì tôi đếm cả prompt thật thay cho "ngữ cảnh + 300".

## b) Chẩn đoán 16 câu thiếu ngữ cảnh của M2-A-final trên dev4 (`diag4.py`, 0 LLM)

Cách phân loại: định vị từng đoạn gold còn thiếu trong cây văn bản, rồi xếp vào một loại.

| Nguyên nhân | Số câu | Câu |
|---|---|---|
| Thiếu Điều dẫn chiếu (cùng văn bản, có dẫn chiếu từ ngữ cảnh) | 3 | ho_mh_04 (10/VBHN-BXD Đ5), h2_mh_04 (33/VBHN Đ45), h2_mh_05 (17/TT-BQP Đ2) |
| Điều có trong ngữ cảnh nhưng **bị cắt** bởi cap | 2 | nodoc_035 (17/TT-BQP Đ3), h2_pa_08 (48/VBHN Đ16) |
| **Điều hiệu lực bị chọn sai** (bug `special()`) | 3 | ho_ta_05, h2_vr_01, h2_vr_04 |
| Đúng văn bản, sai Điều (không có dẫn chiếu) | 3 | ho_md_02 (10/NQ-CP Đ3), h2_md_04 (207/QĐ-BHXH Đ2), h2_mh_01 (71/NĐ-CP Đ4, quy định chung) |
| Phụ lục bị cắt | 2 | ho_md_05, ho_ta_02 |
| Sai văn bản | 3 | ho_md_06 (733 bị nhầm với 732 cùng loạt), h2_pa_10 (1709), h2_md_06 (41/NQ-CP) |
| **Thiếu văn bản sửa đổi/liên kết** | **0** | — |

**Bug Điều hiệu lực:** `special()` lấy Điều chính **cuối cùng** có tiêu đề khớp "hiệu lực\|thi hành", nên thường rơi vào Điều "Trách nhiệm thi hành". Ví dụ: 71/2026/NĐ-CP lấy Điều 57 thay vì Điều 55 "Hiệu lực thi hành"; 658/QĐ-BYT và 750/QĐ-BNNMT lấy Điều "Các Ông, Bà… thi hành" thay vì Điều 2. Tôi tìm ra bug này độc lập, trùng với EFFECT2 của A.

**Với M4 của A:**
- Không có câu nào thiếu do thiếu văn bản sửa đổi, nên phần "mở rộng theo relations" không có dữ liệu ủng hộ. A cũng đo DELTA_REL được +0. Đề nghị **bỏ** phần này khỏi M4.
- Nhóm "Điều bị cắt" (2 câu) được `XREF_FULL` của A xử lý, không phải bản thân phần dẫn chiếu.

## c) Hướng thay thế: SUBQ, truy hồi theo từng vế câu hỏi

**Cách làm** (`h_core.py`: `subq_expand`, cờ `SUBQ`):
- Câu hỏi có ≥2 vế (`subquestions()` tất định của C1) được nhúng **từng vế**.
- Mỗi vế chạy xếp hạng hybrid riêng, rồi:
  - (a) thêm văn bản top của vế đó nếu chưa được chọn (tổng ≤5 văn bản, điều kiện điểm ≥ s1 − DELTA của chính vế);
  - (b) thêm tối đa 2 Điều top của vế trong các văn bản đã chọn mà ngữ cảnh chưa có.
- Ngân sách cộng thêm 9000 ký tự. **Giá trị này đặt trước, không quét.**

**Khác M4 ở đâu:** M4 mở rộng *từ những gì đã lấy* (dẫn chiếu, hiệu lực). SUBQ *truy vấn lại* bằng vế mà embedding của cả câu đã đánh giá thấp, nên nhắm đúng vào lỗi **chọn văn bản** của multi_doc. A tự ghi đây là vấn đề "còn mở".

**Kết quả trên dev4** (161 câu có đáp án, so cặp với M2-A-final 145/161, token 6014/10209):

| Cấu hình | Đủ ngữ cảnh | Câu được thêm (0 câu mất) | Token TB / p90 |
|---|---|---|---|
| + EFF_FIX (= EFFECT2) | 148 | ho_ta_05, h2_vr_01, h2_vr_04 | 6029 / 10319 |
| + SUBQ | 148 | ho_ta_05, **h2_md_04, h2_md_06** | 6509 / 10894 |
| **+ EFF_FIX + SUBQ** | **150** (±0,014) | 5 câu trên; multi_doc 13→**15**/18 | 6532 / **10681** |
| M4f của A (đo bằng `--code H`) | **153** (±0,017) | nodoc_035, ho_mh_04, ho_ta_02, ho_ta_05, h2_pa_08, h2_vr_01, h2_vr_04, h2_mh_04; multi_doc **giữ 13** | 6687 / **12208** |

- **Hai hướng bổ sung cho nhau:**
  - Chỉ M4f lấy được: nodoc_035, ho_mh_04, ho_ta_02, h2_pa_08, h2_mh_04.
  - Chỉ SUBQ lấy được: **h2_md_04, h2_md_06** (multi_doc).
  - Hợp của hai hướng ước được **155/161**.
  - Còn 6 câu không hướng nào lấy được: ho_md_02, ho_md_05, ho_md_06, h2_pa_10, h2_mh_01, h2_mh_05.
- **Đề nghị vòng 2:** cổng SUBQ sang H dưới dạng cờ, đo M4f+SUBQ cùng thước, rồi so bằng LLM.
- **Chi phí SUBQ:** thêm khoảng 1,4 lời gọi embed/câu (song song trên Workers AI, chi phí không đáng kể).
- **Rủi ro SUBQ:** nếu tách vế sai thì kéo thêm văn bản lạc đề. Trên dev4, gate của 12 câu unanswerable không đổi (2/12 bị chặn ở cả 4 cấu hình).

## d) Cảnh báo overfit khi holdout2 trở thành dev (cụ thể, có số)

1. **Dev cũ đã bão hòa, nên tín hiệu chỉ còn ở các câu đã bị soi từng câu.**
   - v2+complex đạt 94/95. 15/16 câu thiếu nằm ở holdout (ho_*) và holdout2 (h2_*).
   - Lỗi từng câu holdout đã bị đọc ở 06; lỗi holdout2 đã bị đọc ở debate 3 vòng 3 và ở vòng này.
   - 9/10 câu mà M4f hoặc SUBQ lấy thêm được thuộc hai tập đó (câu còn lại là nodoc_035).
   - Vậy **dev4 chính là tập dùng để chẩn đoán, và cũng là tập dùng để chấm**. Mọi mức tăng ở đây nên coi là **cận trên**.
2. **Holdout3 không thể kiểm khả năng tổng quát sang văn bản mới.** Gold của dev4 đã phủ **98/108** văn bản trong kho. Những luật dựa trên định dạng văn bản (tiêu đề "Hiệu lực thi hành", dạng "… Thông tư này") chỉ được kiểm trên chính các văn bản đó.
   - Đề nghị: holdout3 (hoặc một phần holdout3b) hỏi về **10 văn bản chưa có trong gold** và/hoặc văn bản **mới ingest**. Như vậy cũng kiểm luôn ưu tiên "cập nhật tăng dần".
3. **Thước "đủ ngữ cảnh" bị đẩy lên bằng cách thêm token.** Đọc nguyên văn bản luôn làm nó tăng. Nên luôn báo kèm Δtoken, và so ở **cùng mức p90**.
   - M4f: +8 câu, token p90 +2,0k (+20%).
   - EFF_FIX+SUBQ: +5 câu, token p90 +0,47k.
4. **Đủ ngữ cảnh chưa phải Perf. Có bằng chứng ngay trên dữ liệu cũ:**
   - h2_vr_01 và h2_vr_04 (2/8 câu M4f lấy thêm) đã có **J = 1,0** ở lượt chạy holdout2 debate 3. Đoạn "có hiệu lực…" mà chúng thiếu không cần cho câu trả lời.
   - Vì vậy phần tăng đủ ngữ cảnh của EFFECT2 có thể **không** chuyển thành tăng Perf.
5. **Thước 0-LLM không thấy U và J:**
   - 10/12 câu unanswerable của dev4 bị chặn bởi cờ `insufficient` của LLM, chỉ 2 câu bị chặn bởi cổng.
   - Ngữ cảnh dài hơn hoặc nhiều văn bản hơn có thể làm LLM *trả lời* câu không có đáp án, hoặc làm J giảm do "lost in the middle".
   - Bắt buộc phải đo bằng LLM, gồm cả nhóm unanswerable, trước khi chốt.
6. **Tham số chọn trên dev4:** `XREF_MAX 2`, `XREF_CAP 1500`, `EXP_BUDGET 4500` của A được quét trên dev4. SUBQ_CAP 9000 và SUBQ_MAXDOCS 5 của tôi đặt trước, không quét. Cả hai bộ tham số cần được **đăng ký trước khi mở holdout3** (file đóng băng, có hash).
7. **Dev4 tập trung vào vài văn bản:** 49/VBHN-VPQH có 7 câu, 13/VBHN-BXD 6, 73/NĐ-CP 6, 48/VBHN 5, 33/VBHN 5. Một luật khớp định dạng của 1–2 văn bản (ví dụ VBHN) có thể ăn 5–7 câu.

## File mới/đổi trong `C:\LegalRAG\experiments\H2\`

| File | Nội dung |
|---|---|
| `ctxsuff.py` | Bước đo của thước chung (chọn code bằng `--code`, chặn holdout3) |
| `protocol.py` | Thêm chế độ `--ctx-base/--ctx-cand` (so cặp 0-LLM theo nhóm) |
| `diag4.py` | Phân loại nguyên nhân thiếu ngữ cảnh |
| `h_core.py` | Cổng các nút I1 và prompt v2/v3 của A (khớp 96/96); tập `dev4`/`holdout3`; `EFF_FIX` (`special`); `SUBQ` (`subq_expand`) |
| `runs/` | `ctx_{r3,final,final_codeH,eff,subq,effsubq,m4f_codeH}.json`, `diag4_final.jsonl` |

## Nguồn
- Xie et al., sub-question coverage, NAACL 2025, arXiv 2410.15531 — https://arxiv.org/abs/2410.15531 (cơ sở cho việc xử lý theo vế câu hỏi)
- Bên A: `docs/research/debate4/A_round1.md`; debate 3: `docs/research/debate3/B_round3.md`
