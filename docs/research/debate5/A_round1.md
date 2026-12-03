# Debate 5, vòng 1: bên A (truy hồi tất định)

Ngày 2026-12-01. Bên A không thêm lời gọi LLM nào vào pipeline. Chi phí thí nghiệm 0 USD (Ollama bge-m3 chạy local, codex luna/sol).
- Code: `C:\LegalRAG\experiments\D5\A\`
  - `a_core.py`: import `experiments/H/h_core.py` ở chế độ chỉ đọc, thay `select_docs`/`assemble` lúc chạy. Không sửa file nào trong H/H2.
  - `measure.py`: thước 0-LLM, cùng định nghĩa với `H2/ctxsuff.py`.
  - `why.py`, `persets.py`, `run_llm.py`, `analyze_llm.py`.
  - Cache riêng: `qemb_bge_A.npz` (ghi atomic) và `llm_cache.json`.
- Kết quả: `experiments/D5/A/runs/m_dev5_{base,v1,v2,v3}.json`, `why_dev5_base.jsonl`.
- **Trạng thái:** phần 0-LLM đã xong. Phép so cặp LLM cho A2 trên holdout3+holdout4 **đã dừng vì codex hết quota** ("try again at 3:44 PM", xem `runs/A2s0_h34.log`). **Chưa có số Perf nào.** Các câu đã sinh xong nằm trong `llm_cache.json`; chạy lại cùng lệnh sau 15:44 sẽ dùng lại cache: `run_llm.py h34 A2s0 "<cfg_A2_lean15.json>" --samples 1`.

## 1. Tái tạo baseline (M2-A-final, bge-m3) [ĐO]
| Tập | Đủ ngữ cảnh | Token TB/câu | USD/câu [ƯT] |
|---|---|---|---|
| dev4 | 146/161 | 6.684 | 0,00197 |
| holdout3 | 39/42 | 7.497 | 0,00217 |
| holdout4 | **62/74** (khớp số baseline) | 7.836 (khớp 7,8k) | 0,00226 |
| **dev5** | **247/277** | 7.120 | 0,00208 |

USD [ƯT] = token vào × 0,25e-6 + 0,0003. Số hạng 0,0003 là phần token ra, embedding và vector, suy từ base holdout4.

## 2. Chẩn đoán 30 câu thiếu ngữ cảnh trên dev5 [ĐO] (`why_dev5_base.jsonl`)
| Nguyên nhân | Câu | Ghi chú |
|---|---|---|
| Bug Điều hiệu lực: `special()` lấy Điều "trách nhiệm **thi hành**" cuối văn bản, bỏ sót Điều "có **hiệu lực**"; không lấy Điều chuyển tiếp | valid_011, valid_020, ho_ta_05, h2_vr_04, h4_vr_02 | 5 |
| Bug XREF: dẫn chiếu nội bộ "Điều N … này" bị coi là dẫn chiếu ra ngoài | ho_mh_04, h2_mh_02, h2_mh_04, h3_md_10, h4_pa_04, h4_mh_02 | 6 |
| Điều cần dùng nằm ở hạng 6–9 của văn bản top-1 (TOP1 = 5) | h4_sg_11, h4_mh_10, h4_mh_13, h3_pa_05, (ho_mh_04) | 4–5 |
| Văn bản thứ hai đã được chọn, nhưng Điều cần là Điều xếp hạng 2 (TOPN = 1) | h4_md_08, h2_md_06, h3_md_10 | 3 |
| Văn bản thứ hai **không được chọn**: dense lệch 0,056–0,067 so với s1, vượt DELTA 0,04 | h4_md_04 (76/NĐ), h4_md_05 (22/CĐ), h4_md_11 (10/QĐ-TTg) | 3 |
| Văn bản dense top-1 bị rơi ở xếp hạng hợp nhất (fused) 4 | h2_pa_10 | 1 |
| Mục/phần trong văn bản dài không có Điều (KH, NQ, TB), hoặc gold dạng danh mục | ho_md_02, ho_md_05, ho_md_06, h4_md_01, h4_md_11 (phần của 1709), h2_mh_01 (Điều hạng 32) | khó, chưa sửa |

Như vậy, của 5 câu multi_doc thiếu ở holdout4: 3 câu do **không chọn văn bản 2**, 1 câu do Điều hạng 2 của văn bản 2, 1 câu (h4_md_01) nằm trong mục sâu của văn bản dài.

## 3. Thành phần và ablation, 0-LLM, dev5 (277 câu có đáp án) [ĐO]
| Biến thể | Đủ ngữ cảnh | Δ | Token TB | Δ token | Ngữ cảnh đổi /301 |
|---|---|---|---|---|---|
| base | 247 | — | 7.120 | — | 0 |
| EFF (thêm Điều "hiệu lực", **thêm chứ không thay**) | 250 | +3 | 7.228 | +108 | 158 |
| EFF + TRANS (thêm Điều chuyển tiếp) | 252 | +5 | 7.399 | +279 | 214 |
| XREF2 (tham số M4f) | 254 | +7 | 7.722 | +602 | 191 |
| DENSE1 (luôn giữ văn bản dense top-1) | 248 | +1 | 7.144 | +24 | 3 |
| TOPN = 2 | 250 | +3 | 7.606 | +486 | 150 |
| DEEP: TOP1 = 8 nếu câu ≥ 2 vế | 252 | +5 | 7.911 | +791 | 133 |
| DOC2: thêm 1 văn bản trong top-4 hợp nhất, dense ≥ s1 − 0,07 | 250 | +3 | 7.530 | +410 | 40 |
| SUBQD (văn bản top của từng vế, tách vế tất định) | 247 | **+0** | 8.098 | +978 | 88 → **bỏ** |
| K20 (tham chiếu) | 262 | +15 | 13.484 | +6.364 | 252 |

Không biến thể nào làm mất câu đủ ngữ cảnh nào (0 câu mất ở mọi dòng).

### Ghép thành phần [ĐO]
| Cấu hình | dev4 | h3 | h4 | **dev5** | Token dev5 / h4 | USD/câu h4 [ƯT] |
|---|---|---|---|---|---|---|
| base | 146 | 39 | 62 | 247 | 7.120 / 7.836 | 0,00226 |
| **A1 = core** (EFF+TRANS + XREF2 + DENSE1) | 154 | 40 | 65 | **259 (+12)** | 8.023 / 9.050 | 0,00256 |
| core + DEEP / + TOPN2 / + DOC2 | 154/155/154 | 41/40/40 | 68/66/67 | 263 / 261 / 261 | 8.814 / 8.507 / 8.465 | |
| all (core + DEEP + TOPN2 + DOC2, cap 6000) | 155 | 41 | 71 | 267 (+20) | 9.846 / 11.409 | **0,0031: vượt trần 0,003** |
| **A2 = lean15** (như all, nhưng Điều thêm do DEEP/TOPN2 cắt ở 1.500 ký tự) | 154 | 40 | **71** | **265 (+18)** | 8.801 / 10.138 | 0,00283 |
| lean15, DOC2 chỉ khi câu ≥ 2 vế | 154 | 40 | 70 | 264 | 8.595 / 9.894 | 0,00277 |
| lean15 + XREF_CAP 1000 | | | 69 | 263 | 8.686 | |

Cấu hình đầy đủ: `experiments/D5/A/cfg_A1_core.json`, `cfg_A2_lean15.json`.

- **A2 trên holdout4: 62 → 71/74.** multi_doc dev5 34 → 38/44; multi_hop 34 → 40/44.
- A2 gỡ được 3/5 câu multi_doc thiếu ở holdout4 (h4_md_04, h4_md_05, h4_md_08), trong đó 2 câu thuộc nhóm "K20 không gỡ được". Câu h4_md_01 và h4_md_11 vẫn thiếu.
- `t_det` p50: 56 → 58 ms [ĐO, máy dev đang tải]. Tác động độ trễ [ƯT]: +1,7k token vào ≈ +0,12 s wall/câu.
- Cost [ƯT] trên dev5: −2·log2(0,00250/0,00208) ≈ **−0,53 Cost, tức −0,13 Total**. Muốn hòa Total thì cần ΔPerf ≥ khoảng +0,3. Đây là ngưỡng **hòa Total**; theo BRIEF, Perf được xét trước.

## 4. Đề xuất cho vòng 2
1. **A1 (core):** sửa 2 bug đã biết theo kiểu "thêm, không thay". Rẻ (+13% token) và không làm mất câu nào.
2. **A2 (lean15):** A1 + độ sâu Điều có giới hạn + Điều hạng 2 của văn bản phụ + văn bản 2 với ngưỡng 0,07. Cấu hình này đạt +18 câu đủ ngữ cảnh, vẫn dưới trần chi phí trên holdout4.
3. Bỏ SUBQD (+0) và K20 (gấp đôi token).

## 5. Rủi ro và hạn chế (để C soi)
- **Overfit:** mọi thành phần sinh từ lỗi dev5 đã đọc. DOC2 0,07 và DEEP_K 8 được chọn từ chính các câu này. Riêng 2 bug (EFF, XREF) là sửa cấu trúc tổng quát.
- **Vết xe debate 4:** M4f tăng 36 → 39/42 nhưng ΔPerf = +0,15 ± 0,33, vì verify/abstain đổi khi ngữ cảnh đổi. Ở đây ngữ cảnh đổi ở **256/301 câu**, nên rủi ro flip là có thật. Chỉ LLM + judge mới trả lời được.
- **LLM chưa xong.** `run_llm.py` chỉ chạy LLM trên câu có ngữ cảnh đổi; câu không đổi tính d = 0, vì prompt trùng thì output trùng qua cache. Mỗi cấu hình 1 mẫu, judge sol theo lô 6. Smoke test 2 câu: h4_md_08 7,25 → 8,58; h4_vr_02 8,5 → 9,25 [ĐO, n = 2, không dùng để kết luận].
- Sự cố khi chạy: cache embedding bị hỏng 1 lần do npz giữ file mở trên Windows. Đã khôi phục từ bản gốc (chỉ đọc), cất file hỏng thành `qemb_bge_A.npz.corrupt_1350`, và chuyển sang ghi atomic. Số 0-LLM ở trên chạy lại sau khi sửa (v2, v3); v1 chạy trước khi file hỏng.

## Nguồn
- Miller, "Adding error bars to evals": https://arxiv.org/abs/2411.00640 (SE so cặp)
- `docs/research/10_complex_questions.md`, `debate4/final_holdout3.md`
