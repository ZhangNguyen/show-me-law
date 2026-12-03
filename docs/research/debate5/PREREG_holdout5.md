# Đăng ký trước: chấm holdout5 (debate 5)

Bản nháp do bên C viết ở vòng 3, ngày 2026-12-01. Bản này **có hiệu lực khi điều phối điền hash ở §2 và ký ở §9**, và phải được ký **trước** khi bất kỳ ai mở `data/eval/holdout5_blind.jsonl`.
Không bên nào (A, B, C) đã đọc holdout5. Bên C chỉ biết các thông tin công khai trong RESULTS_LOG: bộ đề có 100 câu, gồm multi_hop 20, multi_doc 20, paraphrase 18, …

## 1. Cấu hình (tối đa 2 ứng viên, cộng base)

| Tên | Truy hồi | Sinh và chính sách trả lời | Lượt 2 |
|---|---|---|---|
| **BASE** | M2-A-final: `experiments/H/runs/FROZEN_d4.json` → `M2-A-final.cfg`, embedding bge-m3 (`data/index/bge-m3/vectors.npy`, câu hỏi qua Ollama `bge-m3`) | prompt v2 (≤ 60 từ), verify v3; **strict**: từ chối khi LLM báo `insufficient` hoặc không có trích dẫn nào kiểm được | không |
| **K1 = BASE + P2 + R** (bắt buộc) | như BASE | prompt v2, verify v3; **P2**: một lần sinh được chấp nhận khi có ≥ 1 trích dẫn kiểm được, **và** (`insufficient` = false **hoặc** số trích dẫn kiểm được, sau khử trùng, ≥ 2) | **R**: chỉ bật khi lượt 1 báo `insufficient` hoặc không có trích dẫn kiểm được. Ngữ cảnh lượt 2 = lượt 1 với TOP1 20 / TOPN 5, cộng mở rộng theo vế câu hỏi (≤ 9.000 ký tự), không đặt trần token. Bỏ lượt 2 nếu prompt lượt 2 trùng từng byte với prompt lượt 1. Kết quả cuối: dùng lượt 2 nếu lượt 2 được P2 chấp nhận **hoặc** lượt 1 không được chấp nhận; ngược lại dùng lượt 1 |
| **K2 = A3 + P2 + R** (có điều kiện) | `experiments/D5/A/cfg_A3.json` (A3 = A2 giảm token) | như K1 | như K1, trên nền truy hồi A3 |

- **K2 chỉ được chấm khi đủ cả hai điều kiện**, cả hai do A chứng minh và điều phối xác nhận **trước khi đóng băng**:
  - (a) đã đo LLM 2 mẫu trên dev5 bằng chính runner đóng băng;
  - (b) qua mọi ràng buộc ở §5 trên dev5, **sau khi đã cộng R**.
- Nếu K2 không đủ điều kiện, holdout5 chỉ chấm BASE và K1.
- **Cách báo `retrieved_refs`:** mọi cấu hình dùng `refs=expand`. Khối "toàn văn" được báo thành các Điều của văn bản đó, xếp theo hạng dense. Thay đổi này chỉ ảnh hưởng phần báo cáo, không đổi prompt.

## 2. Đóng băng (điều phối điền trước khi chạy)
- **Runner:** `experiments/D5/final/run_final.py`.
  - Runner từ chối tập `holdout5` nếu không có cờ `--final`.
  - Runner ghi sha256 của mọi file code nó import và của từng file cfg vào `experiments/D5/final/FROZEN_d5.json`.
- **Hash cần chép vào đây từ `FROZEN_d5.json`:**

| Mục | Giá trị |
|---|---|
| sha256 `FROZEN_d5.json` (bản 20:33) | `2ad3d699294c3d1a97a770b2a8bef375d309b3fce424a433cedfa2dd52fa5a76` |
| sha256 `run_final.py` | `2489a8920e7bf30dd5f506e0a943f2f4bd5c520f640fbcf7c90ce85a809318cc` |
| sha256 `final_core.py` | `77b63b25eaf72307801626a5c77895187757cd58fbf3efdd1180158850b7f8e8` |
| sha256 `score_final.py` | `d76f912fc76f77b41ba7c88aecaec9f7ea35fc75ea121c80eded69bf0ee00914` |
| sha256 `llm.py` (final) / `H/h_core.py` / `H2/judge.py` / `H2/protocol.py` | `1812e732…29903` / `31c8ea2d…0757b` / `5bb56eae…236dc4` / `aae36e47…a7de7` (đầy đủ trong `FROZEN_d5.json`) |
| sha256 bảng `CONFIGS` (base / K1 / K2) | `8ee34f2f93bb4b61ec0c44285eadbf1509c24c3924e240eed5f3ae10bff2378a` |
| sha256 `cfg_A3.json` (= `D5/A/cfg_A3.json`) | `7b3d8ad90fca9e0e503e2f2237f04a3962ee8e8fd7678798e317aba247df3012` |
| sha256 `data/index/bge-m3/vectors.npy` | `f404e1d1658ca8e5757bdc2257b9bec20ea96c70ef6c4b9796ef08e10ff8da98` |

- `freeze.py --check` trả về OK lúc kiểm (20:3x).
- Nếu sửa `score_final.py` theo các việc (a) và (b) bên dưới thì **phải tạo lại `FROZEN_d5.json` rồi cập nhật bảng này**.

- Danh sách file được băm (theo `freeze.py`): `final_core.py`, `run_final.py`, `score_final.py`, `freeze.py`, `llm.py`, `cfg_A3.json`, `H/h_core.py`, `H/runs/FROZEN_d4.json`, `H/vendor/*.py`, `H2/judge.py`, `H2/protocol.py`, `H2/rubric.py`, `scripts/eval/score.py`, `data/index/bge-m3/vectors.npy`, cùng sha256 của bảng `CONFIGS`.
- **Điều kiện tiên quyết** (bên C kiểm, xem `C_round3.md`):
  - Chạy runner đóng băng trên dev5 từ cache phải tái tạo đúng số vòng 2 của B: Perf BASE 8,885; K1 9,170; ΔPerf K1 − BASE +0,285 ± 0,085 (2 mẫu, `refs=expand`).
  - Sai lệch > 0,005 ở bất kỳ số nào thì **không được đóng băng**.
  - **Kết quả kiểm: ĐẠT.** C kiểm hai lần.
    - Lần 1: kiểm file chạy của B trong `final/runs`.
    - Lần 2: C tự chạy lại `run_final.py` trên **bản sao** của code đã băm (cùng sha256), ở chế độ `--cache-only`, 0 lời gọi mới.
    - Kết quả cả hai lần: 12/12 tổ hợp (2 cấu hình × 2 mẫu × 3 tập con) trùng 100% bản ghi so với vòng 2; judge trùng 100%; Perf 8,885 / 9,170; Δ +0,285 ± 0,085.
  - Nếu code bị sửa sau lần kiểm này thì phải kiểm lại bằng `D5/C/verify_final.py`.
- **Hai việc phải xong trước khi đóng băng**, vì `score_final.py` hiện chưa làm:
  - (a) cơ chế dùng lại J của BASE cho câu trả lời trùng (§3.2). Hiện score chấm toàn file, nên câu không đổi bị chấm lại theo lô và lệch tối đa +0,006 trên dev5;
  - (b) lần chấm lại độc lập bằng nonce trên các câu đổi (§3.3).
  - Nếu điều phối quyết định không sửa `score_final.py` thì §3.2 được thay bằng "chấm toàn file, báo riêng Δ ở câu không đổi", còn §4 (ii) vẫn phải chạy, có thể bằng `D5/C/rejudge.py`.
- **Sau khi mở holdout5:**
  - Không sửa code, cfg, prompt hay ngưỡng.
  - Câu bị lỗi hạ tầng (codex hết quota hoặc timeout) chỉ được chạy lại **đúng câu đó, với đúng prompt đó**, và phần đã có được lấy lại từ cache.
  - Mọi lần chạy lại được ghi vào log.

## 3. Cách chạy và chấm
1. **Mẫu sinh:** mỗi cấu hình chạy **2 mẫu** luna (`gpt-6-luna`, effort low, NONCE 0 và 1). Mẫu s của BASE và mẫu s của mọi ứng viên dùng cùng NONCE. Câu có prompt trùng từng byte thì lấy lại cùng output từ cache.
2. **Judge:** `gpt-6.1-sol`, đúng prompt của `H2/judge.py`, chấm theo lô 6 câu, thứ tự câu theo gold.
   - BASE được chấm trên **toàn bộ file**.
   - Ứng viên: câu trả lời trùng hoàn toàn với BASE cùng mẫu (cùng `answer` và cùng `abstain`) **dùng lại điểm J của BASE** (đề xuất của A, loại bỏ nhiễu chấm lại cả lô). Chỉ các câu trả lời khác BASE được chấm, theo lô 6 câu có thứ tự gold.
   - Câu bị từ chối có J = 0 và không gọi judge.
3. **Chấm lại để kiểm độ bền:** chấm thêm **1 lần sol độc lập** (nonce khác) cho mọi câu có câu trả lời khác BASE, ở cả hai nhánh, cả 2 mẫu. Lần chấm này **chỉ dùng cho điều kiện (ii) ở §4**, không thay số chính.
4. **Tính Perf:** theo `H2/protocol.py` (`per_question`, `paired`), không sửa.
   - Perf = trung bình câu có đáp án + trung bình câu không có đáp án.
   - Mỗi câu được lấy trung bình qua 2 mẫu trước, rồi mới so cặp BASE–ứng viên theo câu.
   - SE = độ lệch chuẩn của hiệu theo câu / √n, tính riêng phần có đáp án và phần không có đáp án, rồi cộng theo kiểu căn tổng bình phương (Miller, arXiv 2411.00640).

## 4. Luật quyết định (đăng ký trước)
Với mỗi ứng viên Ki (K1, và K2 nếu được chấm), **Ki thắng BASE** khi thỏa **cả ba** điều kiện:
- (i) ΔPerf(Ki − BASE) > 2·SE (số chính, §3.2);
- (ii) ΔPerf tính lại bằng lần chấm lại (§3.3) > 0;
- (iii) qua mọi ràng buộc ở §5 trên holdout5.

Chọn cấu hình cuối:
- **Chỉ K1 thắng:** chọn K1.
- **Chỉ K2 thắng:** chọn K2.
- **Cả hai cùng thắng:**
  - So cặp K2 − K1, cùng cách tính.
  - Nếu ΔPerf(K2 − K1) > 2·SE thì chọn K2.
  - Nếu không, chọn K1, vì K1 rẻ hơn và nhanh hơn (BRIEF: hòa Perf thì xét cost/time).
- **Không ứng viên nào thắng:** giữ BASE. Vẫn báo Δ ± SE của từng ứng viên, nói rõ là "hòa", không làm tròn thành "tốt hơn".
- **Không có ngoại lệ hậu kiểm** (ví dụ "gần 2SE", "thắng ở nhóm X").
- So nhiều cấu hình: tối đa 2 so sánh với BASE. Ngưỡng 2SE giữ nguyên, không hiệu chỉnh thêm. Rủi ro dương tính giả được chấp nhận vì luật chọn K1 khi K1 và K2 hòa.

## 5. Ràng buộc cứng [ƯT]
Tất cả tính theo mô hình rubric 06 (`H2/rubric.py`): token = ký tự/3, `wall = 1,80 + 0,0737·in_k + 5,59·out_k` s, embed 0,15 s, vector 0,05 s. Tính trên holdout5, lấy trung bình 2 mẫu.

| Ràng buộc | Ngưỡng |
|---|---|
| USD/câu (giá rubric 06) | ≤ 0,003 |
| wall p50 / p95 | ≤ 5 s / ≤ 10 s |
| Chữ đầu tiên p50 | **≤ chữ đầu p50 của BASE + 0,10 s** (ngưỡng tương đối, BRIEF vòng 2). Với câu chạy lượt 2, chữ đầu tính từ token đầu của lượt 2 (cách tính bảo thủ của B) |

Ngưỡng tuyệt đối 2,5 s không dùng ở đây. Ngưỡng này sẽ được kiểm bằng độ trễ đo thật trong spike Cloudflare (GĐ1).

## 6. Báo cáo bắt buộc (kể cả khi thua)
1. **Bảng tổng:** Perf, Cost, Time, Total của từng cấu hình (2 mẫu, kèm độ lệch giữa 2 mẫu); ΔPerf ± SE; ΔTotal ± SE; kết luận theo §4.
2. **Δ tách riêng:**
   - phần **câu có đáp án** / phần **câu không có đáp án**, kèm số câu không có đáp án bị lọt (có trích dẫn);
   - câu **có chạy lượt 2** / câu không chạy, kèm tỉ lệ chạy lượt 2;
   - theo nhóm câu: multi_hop, multi_doc, paraphrase, …
3. **Số câu tốt lên / kém đi**, kèm danh sách các câu kém đi trên 2 điểm.
4. **Ràng buộc [ƯT]:** token vào/ra trung bình, p90; USD; wall p50/p95; chữ đầu p50.
5. **Độ bền:** Δ ở lần chấm lại; số điểm J đổi giữa hai lần chấm.
6. **Số biến thể đã thử trên dev5** trước khi đóng băng:
   - A: khoảng 25 biến thể truy hồi;
   - B: R vòng 1, 3 kiểu lượt 2 có trần (0-LLM), planner/PK;
   - C: prompt v4, v5, P, P2.
7. **Dòng ghi `RESULTS_LOG.md`**, kể cả khi kết quả là "giữ BASE".

## 7. Dự báo ghi trước [ƯT] (để đối chiếu sau, không dùng để quyết định)
- **K1:** ΔPerf khoảng +0,2 đến +0,4.
  - Phần lợi của K1 tỉ lệ với tần suất LLM từ chối nhầm câu có đáp án: dev5 4,7%, holdout4 6,8%.
  - Trên dev5 đạt +0,285 ± 0,085, toàn bộ đến từ các câu bị từ chối.
- **K2:** K1 cộng thêm khoảng 0,05–0,2.
  - Ở các câu chưa soi, A3 cho khoảng −0,02/câu.
  - Phần lợi của A3 tỉ lệ với số câu thiếu ngữ cảnh do đúng các lỗi A đã sửa.
- **Ngưỡng 2SE dự kiến** trên khoảng 90 câu có đáp án với 2 mẫu: **0,25–0,30**.
  - Có khả năng đáng kể K1 cho kết quả "hòa" dù Δ dương.
  - Khả năng K2 thắng K1 rõ ràng là thấp.

## 8. Rủi ro đã biết
- dev5 đã bị soi. Mọi tham số được chọn sau khi nhìn dev5. Riêng R và P2 phụ thuộc vào cờ `insufficient` có sẵn, không có ngưỡng mới, ngoại trừ ngưỡng "≥ 2 trích dẫn" của P2, chọn từ 2 câu bị lọt.
- Ở holdout5 có ít câu không có đáp án, nên **mỗi câu không có đáp án bị lọt mất khoảng 0,75/n_unans Perf**, khoảng 0,08–0,1.
- Cost và Time chỉ là [ƯT]. Độ trễ thật trên Cloudflare chưa đo.

## 9. Ký đăng ký
| Vai trò | Xác nhận | Thời điểm |
|---|---|---|
| Điều phối (điền hash §2, xác nhận K2 đủ/không đủ điều kiện) | Hash §2 khớp (`freeze.py --check` OK, sha256 FROZEN_d5.json = `2ad3d699…5a76`). **K2 KHÔNG đủ điều kiện**: chưa có số LLM 2 mẫu trên dev5 lúc đóng băng (lượt đo của A dừng để dành quota codex cho holdout5; A tự dự báo K2 sát/vượt ràng buộc). Holdout5 chấm **BASE và K1**. **Không sửa `score_final.py`**: §3.2 thay bằng "chấm toàn file, báo riêng Δ ở câu không đổi"; §4 (ii) chấm lại sol bằng nonce trên các câu đổi, script viết sau khi chạy nhưng chỉ đọc file run/judge, không đổi luật. | 2026-12-01 20:40 |
| A / B / C đồng ý nội dung | xem `A_round3.md`, `B_round3.md`, `C_round3.md` | |

## 10. Sửa lỗi hạ tầng trước khi mở holdout5 (điều phối, 2026-12-01 20:45)
- Lần gọi `run_final.py holdout5 base --final` đầu tiên crash ở bước kiểm hash, **trước khi nạp đề**: `AttributeError: module 'freeze' has no attribute 'verify'` (`final_core` đưa `experiments/H` lên đầu sys.path nên `import freeze` lấy nhầm `H/freeze.py`). Không câu holdout5 nào được nạp hay sinh.
- Sửa: đổi thứ tự import trong `run_final.py` (`import freeze` trước `import final_core`), không đổi logic nào khác. Bản trước: `run_final.py.prefix_bak`, `FROZEN_d5.pre_fix_2038.json`.
- Đóng băng lại: sha256 `FROZEN_d5.json` = `e7698e6db8ae3db127e73ab1e82572d75f71b289e84a88ee89e186526eda68ac`; khác bản cũ đúng 1 mục (`run_final.py` → `2a2967b4…ec5bec50`).
- Kiểm tái tạo lại `check_repro.sh` (cache-only, 0 lời gọi mới): base 8,885, K1 9,170, Δ +0,285 ± 0,085, pass_all_hard = true — khớp vòng 2.
