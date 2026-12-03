# Debate 4, vòng 1: bên A cài M4 (mở rộng ngữ cảnh theo cấu trúc)

Ngày 2026-11-30.
- Không gọi LLM, không gọi codex, không dùng OpenRouter; 0 USD. Chưa mở `holdout3_blind.jsonl`.
- Code ở `C:\LegalRAG\experiments\H\`: `h_core.py` thêm cờ M4, mặc định tắt (khi tắt, kết quả trùng M2-A-final). Script đo: `d4_suff.py` → `runs/d4_suff.json`.
- **Dev mới = dev4** = v2 (68) + complex (31) + holdout (34) + holdout2 (40) = 173 câu, trong đó 161 câu có đáp án. Đã thêm vào `h_core.SETS`.
- Chỉ số **[ĐO]**, không cần LLM:
  - Độ đủ ngữ cảnh: mọi đoạn `source_excerpt` gold đều nằm trong ngữ cảnh.
  - Token vào/câu: ký tự ngữ cảnh /3, cộng khoảng 300 token prompt.
  - `t_det` (Python).
- Cost/Time chỉ là **[ƯT]** suy từ token.

## 1. Chẩn đoán M2-A-final trên dev4: 145/161 câu đủ ngữ cảnh

Tôi cho script định vị đoạn gold còn thiếu và kiểm xem văn bản chứa nó có được chọn hay không (`d4_suff.py --why/--diag`). Có 16 câu thiếu:

| Loại thiếu | Số câu | Ví dụ | Nguyên nhân cấu trúc |
|---|---|---|---|
| Đã chọn văn bản, thiếu **Điều được dẫn chiếu nội bộ** | 6 | nodoc_035 "khoản 3 Điều 3 Thông tư này", h2_pa_08/h2_mh_04 "Điều 16/45 của Luật này", h2_mh_05 "khoản 1 Điều 2 Thông tư này" | **Bug XREF:** regex cũ coi mọi "Điều N + (của) Luật/Thông tư…" là dẫn chiếu ra ngoài, kể cả khi theo sau là "… **này**". Ngoài ra, xref cũ chỉ quét top-3 Điều, không quét các khối khác. |
| Đã chọn văn bản, thiếu **Điều hiệu lực** | 4–5 | h2_vr_01 (71/NĐ-CP Điều 55), h2_vr_04 (658/QĐ-BYT Điều 2), ho_ta_05 (750 Điều 2) | **Bug `special()`:** nó lấy Điều *cuối cùng* có tiêu đề chứa "hiệu lực\|thi hành". Ở QĐ/NQ, Điều cuối là "… chịu trách nhiệm **thi hành**", nên Điều "có **hiệu lực**" bị bỏ qua. Điều chuyển tiếp cũng không được lấy. |
| Đã chọn văn bản, thiếu phụ lục hoặc Điều xếp hạng thấp | 3 | ho_ta_02, ho_md_02, ho_md_05 | Dòng bảng ngắn; Điều đứng hạng 8 trở xuống |
| **Không chọn văn bản** | 4 | ho_md_06 (733 là văn bản cùng loạt với 732), h2_md_06 (41/NQ-CP), h2_pa_10 (1709) | Lỗi chọn văn bản, không phải lỗi ghép ngữ cảnh |

## 2. Thành phần M4 và ablation (dev4, không LLM)

Cờ M4 trong `h_core.py`:
- **EFFECT2** (`special2`): Điều hiệu lực là Điều chính cuối cùng có tiêu đề chứa "hiệu lực". Nếu không có thì quay về luật cũ ("thi hành"). Lấy thêm Điều "chuyển tiếp".
- **XREF2** (`INT_REF`, `expansions`):
  - Nhận dẫn chiếu nội bộ: "Điều N", "Điều N <loại văn bản> này", "Điều N của Luật này".
  - Quét toàn bộ các khối của văn bản đã chọn và mở rộng 1 bước, không đệ quy.
  - `XREF_FULL`: một Điều chỉ được coi là "đã có" khi 1500 ký tự đầu của nó nằm trọn trong ngữ cảnh. Nếu chỉ có bản bị cắt ở SPECIAL/unit thì vẫn thêm.
  - `XREF_RANK`: Điều trùng nhiều từ với câu hỏi được thêm trước.
  - Giới hạn: tối đa 2 Điều/văn bản (`XREF_MAX`), mỗi Điều cắt 1500 ký tự (`XREF_CAP`), **ngân sách cộng thêm 4500 ký tự/câu (khoảng 1,5k token)** (`EXP_BUDGET`).
- **WHOLE_LOW:** khi s1 < 0,57 (dùng lại ngưỡng "thấp" của cổng, không chỉnh mới) và văn bản đầu ≤ 30 000 ký tự (khoảng 10k token), đọc nguyên văn bản đó.
- **APPX** (thêm slice phụ lục) và **TOPN_MULTI / DELTA_REL** (chia slot theo văn bản / kéo văn bản liên kết): đã cài và đo, **bác** (xem bảng).

| Cấu hình | Tổng đủ ngữ cảnh | dev cũ | holdout | holdout2 | multi_doc | multi_hop | table | paraphrase | validity_r | Token TB / p90 |
|---|---|---|---|---|---|---|---|---|---|---|
| r3 (tham chiếu, chưa có I1) | 147/161 | 94/95 | 25/30 | 28/36 | 14/18 | 12/16 | 13/15 | 21/22 | 16/18 | 7552 / 13555 |
| **M2-A-final (mốc)** | **145/161** | 94/95 | 24/30 | 27/36 | 13/18 | 12/16 | 13/15 | 20/22 | 16/18 | **5916 / 10097** |
| + EFFECT2 | 148 | | | | 13 | 12 | 14 | 20 | 18 | 6068 / 10692 |
| + XREF2 (cap 2000, max 3, không có FULL/RANK) | 148 | | | | 13 | 14 | 13 | 20 | 16 | 6531 / 11786 |
| + WHOLE_LOW | 146 | | | | 13 | 12 | 14 | 20 | 16 | 5950 / 10255 |
| + APPX (slice phụ lục) | 145 (**+0**) | | | | | | 13 | | | 6130 / 10131 |
| + TOPN_MULTI=2 (slot theo văn bản) | 145 (**+0**) | | | | 13 | | | | | 6304 / 10925 |
| M4f + DELTA_REL 0,20 / 0,30 (kéo văn bản liên kết) | 153 (**+0** so với M4f) | | | | 13 | | | | | 6585 / 6643 |
| **M4f = EFFECT2 + XREF2(max 2, cap 1500, ngân sách 4500, RANK, FULL) + WHOLE_LOW** | **153/161** | **95/95** | **27/30** | **31/36** | 13/18 | **14/16** | **15/15** | **21/22** | **18/18** | **6568 / 12040** |
| M4f bỏ EFFECT2 | 150 (−3) | 95 | 26 | 29 | 13 | 14 | 14 | 21 | 16 | 6426 / 11342 |
| M4f bỏ XREF2 | 149 (−4) | 94 | 26 | 29 | 13 | 12 | 15 | 20 | 18 | 6102 / 10692 |
| M4f bỏ WHOLE_LOW | 152 (−1) | 95 | 26 | 31 | 13 | 14 | 14 | 21 | 18 | 6535 / 12040 |

Ô trống trong bảng nghĩa là bằng mốc. Quét ngân sách XREF (`M4d*` trong `runs/d4_suff.json`): cap 1000 / ngân sách 3000 mất 1 câu; max 2 / cap 1500 giữ đủ 152 với ít token hơn cap 2000. Tôi chọn max 2 / cap 1500.

**Kết quả M4f [ĐO]:**
- Độ đủ ngữ cảnh tăng từ 145 lên **153/161** (90,1% → 95,0%).
- holdout2 tăng từ 27/36 lên **31/36** (75% → 86%); multi_hop tăng từ 12/16 lên 14/16.
- Leave-one-out xác nhận cả 3 thành phần đều đóng góp.

**Ngân sách token:**
- Token vào trung bình **+11%** so với M2-A-final (5916 → 6568), nhưng vẫn **−13%** so với r3 (7552). Như vậy vẫn giữ được khoảng 40% phần tiết kiệm của I1.
- p90 tăng từ 10,1k lên 12,0k.
- WHOLE_LOW kích hoạt ở 8/173 câu (văn bản 1,9k–7,4k token).
- `t_det` p50 = 31 ms.

**Tác động Cost/Time [ƯT]:**
- Thêm khoảng 650 token vào ≈ +0,00016 USD/câu, tức Cost khoảng −0,27, Time khoảng −0,05. Tổng cộng khoảng **−0,08 Total**.
- Để hòa vốn, M4 cần ΔPerf ≥ +0,16. Phải đo bằng LLM ở vòng 2.
- **Prompt cache:** khi đọc nguyên văn bản, *nếu* provider cache được tiền tố văn bản thì phần này rẻ hơn. Đây là [ƯT], **không** được tính vào rubric: Cost ở trên là giá đầy đủ.

## 3. Phản biện chính mình (để B soi)

1. **Nhiễm dev:** cả 3 quy tắc đều sinh ra từ lỗi trên dev4, kể cả lỗi holdout/holdout2 mà tôi đã đọc.
   - Chúng là sửa lỗi cấu trúc tổng quát, không vá từng câu: regex "… này", chọn "hiệu lực" thay vì "thi hành", ngưỡng s1 có sẵn.
   - Tuy vậy, các tham số `XREF_MAX 2`, `XREF_CAP 1500`, `EXP_BUDGET 4500` được chọn trên dev4. Holdout3 mới là phép thử thật.
2. **Độ đủ ngữ cảnh chưa phải Perf.** Câu đủ ngữ cảnh có thể vẫn trả lời sai, và ngữ cảnh dài hơn có thể làm LLM trích kém đi. Lần đo LLM trước (B vòng 1) cho thấy cờ `insufficient` đổi khi ngữ cảnh đổi.
3. **multi_doc vẫn 13/18:**
   - 3 câu thiếu là lỗi *chọn văn bản* (văn bản cùng loạt / được dẫn chiếu nhưng điểm dense thấp). Chia slot và nới DELTA_REL đều không giúp.
   - 2 câu thiếu Điều nằm ở hạng thấp.
   - Vấn đề này còn mở. Ứng viên cho vòng 2 là kéo văn bản được **dẫn chiếu theo số hiệu trong khối đã chọn**, bất kể điểm dense.
4. Bỏ được hai thành phần mà người dùng đề xuất (APPX, slot theo văn bản), vì số đo cho +0.
5. Đo token vẫn theo quy ước ký tự/3. B đã chỉ ra quy ước này ước thấp khoảng 6%.

## 4. Cấu hình M4f (tag cho vòng sau: `e06m4f`)

```
{"EMB":"06b","S1_HARD":0.40,"S1_LOW":0.57,"VERIFY":"v3","PARSE":"v2","QUOTE":"v2","UNITS":"dense",
 "HEADER_CAP":800,"SPECIAL_CAP":1500,"SL_NB":0,"SLICE_CAP":1500,"TOPN":1,"PICK_SL":2,"PROMPT":"v2",
 "EFFECT2":true,"XREF2":true,"XREF_MAX":2,"XREF_CAP":1500,"EXP_BUDGET":4500,"XREF_RANK":true,"XREF_FULL":true,"WHOLE_LOW":true}
```

Đề nghị cho vòng 2 (khi có quota codex):
- So cặp M4f với M2-A-final trên dev4, mỗi bên 2–3 mẫu, judge sol.
- Áp R1: tính Total-sửa nếu ΔPerf ≥ −2SE.
- Thử thêm luật kéo văn bản được dẫn chiếu theo số hiệu cho multi_doc.

## File
- `h_core.py`:
  - tập `dev4`/`holdout3`;
  - `INT_REF`, `special2`, `expansions`, `apply_budget`;
  - các cờ `EFFECT2 XREF2 XREF_MAX XREF_CAP XREF_RANK XREF_FULL EXP_BUDGET WHOLE_LOW WHOLE_S1 WHOLE_MAX APPX APPX_PICK TOPN_MULTI DELTA_REL MAXDOCS`.
- `test_h.py`: thêm self-check cho `INT_REF`; toàn bộ test PASS.
- `d4_suff.py` → `runs/d4_suff.json`. Chạy với `--why <cfg>` để liệt kê câu thiếu, `--diag` để chẩn đoán.
