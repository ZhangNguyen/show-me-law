# Debate 2, vòng 2: Agent F

Ngày 2026-11-26. Không đọc `C:\AI\RAG`, `04_method_debate.md` hay bất kỳ file `*holdout*` nào.
- Code ở `C:\AI\LegalRAG\experiments\F\`. File chính: `pipeline_final.py`, `exp_r2_eval.py`, `exp_r2_ablation.py`; kết quả trong `r2_*.json`.
- Chi phí vòng này: 0,000015 USD (embed 31 câu để chạy thử CLI). **0 lời gọi LLM**, vì quota free bằng 0 tới 00:00 UTC.
- Ký hiệu: **[ĐO]** là chạy thật; **[ƯT]** là ước tính.

**Theo quyết định của orchestrator:**
1. Toàn bộ bộ complex giờ là **DEV**. Số trên complex dưới đây đều là số dev, và **tôi đã lặp luật trên chính bộ này** (§1.4). Bằng chứng thật phải chờ holdout mù.
2. Trích dẫn VBHN trỏ vào chính VBHN, kèm danh sách "căn cứ pháp lý" để hiển thị.
3. Quy ước nhãn cho phụ lục, bảng và văn bản không có Điều đã được cài vào `pipeline_final.py` (§2.7).

---

## 1. Thí nghiệm vòng 2 (0 LLM)

### 1.1 Trả lời câu hỏi 1 của G: md_04, md_06, vr_02 sửa được không, tốn bao nhiêu?

Chạy `pipeline_final.py` ở chế độ context-only, 1024 chiều, chạy từng câu một [ĐO]:

| Câu | Đủ ngữ cảnh? | Cơ chế quyết định (theo ablation §1.3) | Token ngữ cảnh | ms (Python, máy dev) | USD thêm |
|---|---|---|---|---|---|
| cx_md_04 | **có** | Zoom 4 dòng có trọng số idf trong văn bản top-3. Dòng gold nằm ở điểm b) của mục II.1 trong Điều 1 của QĐ 438 (Điều dài 35k ký tự) | 5,1k | 41 | 0 |
| cx_md_06 | **có** | Kéo văn bản liên kết theo số hiệu, cộng Điều hiệu lực (ưu tiên "hiệu lực" hơn "trách nhiệm thi hành") | 6,7k | 9 | 0 |
| cx_vr_02 | **có** | Thêm danh sách thao tác sửa đổi của văn bản có trích yếu là sửa đổi ("Thay thế Mẫu số 05/TNDN…") | 12,2k | 63 | 0 |

- Chi phí LLM chỉ tăng theo token: khoảng +2–9k token vào so với C_base, tức khoảng +0,0002–0,0009 USD/câu với flash-lite [ƯT].
- Không có lời gọi LLM hay embedding nào thêm.
- md_04 sửa được nhờ 2 thay đổi: tách Điều dài thành node con lồng nhau (I. / 1. / a)) trong `tree.py`, và thêm zoom theo cửa sổ 4 dòng.

### 1.2 So với G_union trên cùng câu hỏi

Cả hai tính token bằng ký tự/3 và đều chạy ở 1024 chiều. Số của G lấy từ `experiments/G/g1b_union.json`; số của tôi chạy bằng `exp_r2_eval.py`.

| | v2 (68) | complex (27 câu có đáp án, toàn bộ là dev) | token p50 / p90 (v2; complex) | gold-Điều trong ngữ cảnh (complex) |
|---|---|---|---|---|
| C_base, lõi top-5 node của tôi | 67/68 | 21/27 | 2,2k; 3,0k | n/a |
| G_union (G, 1024 chiều) | 68/68 | **23/27** (sai md_04, md_05, md_06, vr_02) | 4,4k / 7,4k; khoảng 4,9–5,5k / 6,7–7,9k | khoảng 0,90 |
| **F final** | **68/68** | **27/27** | 4,8k / 8,1k; 5,8k / 10,0k | **0,991** |
| Đọc nguyên top-2 văn bản (G) | 68/68 | 27/27 | 24–27k / 50–77k | n/a |

- **Phản biện G:** với cùng mức token p50 (+0,4–0,9k so với G_union), F sửa thêm 4 câu complex. G_union còn 4 câu sai vì nó thiếu ba thứ: thao tác sửa đổi (md_05, vr_02), Điều hiệu lực ưu tiên đúng (md_06), và zoom theo dòng (md_04).
- Kết luận của G rằng "chỉ đọc nguyên 2 văn bản mới đạt 100%" là sai trên bộ này: F đạt 100% với khoảng 1/5 số token.
- **Điểm yếu của tôi:** 27/27 là số trên bộ đã dùng để lặp luật. Holdout mù sẽ quyết định.

### 1.3 Ablation: mỗi cơ chế sửa câu nào (`r2_ablation.json`, `r2_greedy.json`)

Bỏ từng cơ chế một, đo trên 95 câu (v2 68 + complex 27) [ĐO]:

| Bỏ | Câu bị mất | Token p50 tiết kiệm |
|---|---|---|
| Kéo văn bản liên kết theo số hiệu | md_06 | 0 |
| Điều ban hành + Điều hiệu lực | md_05 | 0,4k |
| Thao tác sửa đổi | md_05 | 0 (chỉ kích hoạt ở văn bản sửa đổi) |
| Zoom theo dòng | md_04 | 0,9k |
| **Zoom theo node** | **0** | **1,7k** → **đã TẮT** |
| **Đọc nguyên văn bản ngắn** | **0** | 0,1k → **đã TẮT** |
| Header, Điều dẫn chiếu (xref), chú thích VBHN, top-2 Điều/văn bản | 0 ở từng cơ chế | 0,1–0,3k mỗi cơ chế |
| Bỏ mọi thứ (còn top-5) | 6 câu (valid_026, md_01, md_04, md_05, md_06, vr_02) | 3,7k |

- Loại bỏ tham lam (greedy) cho thấy có thể tắt thêm xref, header, chú thích VBHN và văn bản ngắn mà vẫn 95/95, ở **4,0k token p50 / 6,2k p90**.
- **Tôi không tắt** xref, chú thích và header, vì ba lý do:
  - debate 1 có bằng chứng xref/chú thích cứu valid_026 và nodoc_031;
  - header chứa khối "được sửa đổi bởi" và ngày hiệu lực, là dữ liệu kiểm hiệu lực;
  - greedy trên chính dev là overfit.
- Đây là điểm có thể nhượng G nếu holdout mù cho thấy chúng không có giá trị.

### 1.4 Thú nhận về việc chỉnh trên dev

Trong vòng này tôi sửa các lỗi thấy được trên complex/v2:
- ánh xạ chunk của C sang node (lấy theo tiền tố, nếu chunk tràn sang node sau thì lấy node cuối);
- node dòng bảng;
- mục con "1.1/1.2" thuộc mục "1";
- tách Điều dài lồng nhau;
- zoom theo dòng;
- chọn Điều hiệu lực.

Đây đều là luật cấu trúc tổng quát, không phải tham số số học. Tuy vậy, cả 27/27 lẫn 68/68 là số **sau khi chỉnh**.

### 1.5 Cổng từ chối: 3 vùng của F so với cổng neo của G, trên cùng dữ liệu, 1024 chiều

Dữ liệu: 95 câu dương, 95 âm LODO (bỏ văn bản gold khỏi kho), 4 câu unanswerable thật. Phân bố s1 ở 1024 chiều (p5/p50/p95): dương 0,64/0,78/0,87; LODO 0,40/0,52/0,69; unanswerable thật 0,49/0,51/0,54/0,69.

| Cổng | Gắn cờ nhầm câu có đáp án | Bắt LODO | Bắt unanswerable thật |
|---|---|---|---|
| F vòng 1: s1 < 0,50 hoặc lệch tỉnh | **0/95** | 41/95 | 2/4 |
| G neo v1 (đăng ký trước) | 2/95 (ta_03, pp_04) | 19/95 | 2/4 |
| G neo v2 (post-hoc) | 2/95 | 22/95 | 3/4 |
| **Chung: từ chối nếu s1 < 0,50, hoặc lệch tỉnh, hoặc (thiếu neo VÀ s1 < 0,62); vùng "thấp" nếu s1 < 0,62 hoặc thiếu neo** | **0/95** | **48/95** | **4/4** |

Phân vùng của cổng chung:
- Câu dương: 89 thường, 6 thấp, 0 từ chối.
- LODO: 48 từ chối, 30 thấp, 17 thường.

**Kết luận:**
- Neo của G một mình gắn cờ nhầm 2/95, nên không đủ để từ chối cứng. Ngược lại, s1 một mình bỏ sót "Quân y 103" và "flycam". Ghép hai tín hiệu bằng AND với vùng thấp thì giữ được 0 cờ nhầm và bắt cả 4 câu thật.
- Các ngưỡng 0,50/0,62 chọn từ vòng 1 và không chỉnh lại. Cách ghép thì là post-hoc trên dev.
- 17/95 LODO vẫn rơi vào vùng "thường". Các câu này phải dựa vào LLM (`insufficient`) và kiểm quote.

### 1.6 Ánh xạ nhãn và chạy thử CLI

```
python pipeline_final.py --in <questions.jsonl> --out <pred.jsonl>                          (context-only)
python pipeline_final.py --in ... --out ... --llm <model> --max-requests 3                  (1 lời gọi/câu; xử lý 429)
```

- Chạy 31 câu complex (chỉ đọc trường `question`) [ĐO]:
  - nạp kho 11–13 s (một lần);
  - embed query qua OpenRouter 0,000015 USD;
  - score.py: recall@5 Điều 0,932, recall@10 0,960;
  - unanswerable: `abstain_no_cite` 1,000 (4/4).
- Ở chế độ context-only, `cited_refs` chỉ là placeholder top-1 node: cite Điều any 0,963, cov 0,605. Nó tồn tại để `abstain_no_cite` phản ánh cổng từ chối. Chất lượng trích dẫn thật phải đo ở chế độ `--llm`.
- **Đề nghị orchestrator chấm ở chế độ context-only** bằng `context` (độ đủ ngữ cảnh), `retrieved_refs`/`context_refs` (recall) và `abstain`.
- `verify()` (kiểm quote nguyên văn, nhãn lấy từ node) có self-check: 1 claim đúng được giữ, 2 claim sai bị loại [ĐO]. **Chế độ LLM chưa chạy end-to-end** vì hết quota.

---

## 2. Pipeline cập nhật (8 thành phần)

Đã đổi theo G: parse trong Worker, Container chỉ cho OCR; 1 lời gọi LLM trên đường nóng; nhóm "căn cứ phụ"; neo của G trong cổng. Đã đổi theo orchestrator: trích dẫn VBHN và quy ước nhãn.

### 2.1 Phát hiện văn bản mới và thông báo
Giữ thiết kế vòng 1, đã trùng với G:
- Cron poll RSS Công báo mỗi giờ trong giờ hành chính.
- Queue: 1 message cho mỗi văn bản.
- `source_items` với `content_hash`.
- Thông báo in-app, cộng email digest.
- Gửi ngay nếu văn bản mới bãi bỏ hoặc sửa đổi văn bản người dùng theo dõi. Việc này dựa vào cạnh `verified` của §2.3.

Chi phí khoảng 0 USD [ƯT]. Rủi ro: Công báo đăng trễ, RSS đổi định dạng.

### 2.2 Tải và parse
- **Đổi theo G:** Queue consumer là **Worker** chạy parser docx/HTML. `tree.py` là bản tham chiếu: 9 ms/văn bản bằng Python [ĐO]. Container scale-to-zero chỉ dùng cho PDF scan.
- **Cây:** preamble, Điều, văn bản con, phụ lục/văn bản kèm theo, section, **row** (dòng bảng kèm dòng tiêu đề, STT, mã TTHC), footnote VBHN, prose. Thêm **subsec lồng nhau** (I. / 1. / a)) cho Điều dài hơn 6000 ký tự.
- **Gate chất lượng:** 11 cờ, tất cả ở file thuộc bộ eval:
  - Điều lặp số trong VBHN;
  - nhãn văn bản kèm theo nhận nhầm "QUY ĐỊNH CHUNG" (tiêu đề Chương) làm tên attachment. Chỉ ảnh hưởng path hiển thị, không ảnh hưởng article. Cần sửa.
- Văn bản có cờ chuyển vào hàng duyệt.
- **Rủi ro:** port sang JS phải giữ nguyên golden test (`exp_f1_citability.py`: 196/196).

### 2.3 Hiệu lực và quan hệ
- **Cạnh strict** (5 luật theo vùng, có trường `scope`): 408 cạnh. Precision 29/30 trên mẫu mới; v1 là 34/40. Recall 46/51 [ĐO]. Nhãn do agent tự gán, cần người duyệt.
- **348 ứng viên còn lại:** 1 lời gọi LLM/văn bản lúc ingest để xác nhận. Đồng thuận với G, khoảng 0,0003–0,0005 USD/văn bản [ƯT].
- `doc_versions` và `node_versions`, có tham số `as_of`.
- Chỉ cạnh `verified` + `scope=whole` mới được phát biểu "hết hiệu lực". Cạnh `partial` hiện như cảnh báo gắn ở node.
- **VBHN (quyết định của orchestrator):** trích dẫn chính là `số VBHN › Điều › Khoản`. "Căn cứ pháp lý" lấy từ chú thích R5 của chính Điều đó (văn bản sửa đổi + điều khoản sửa đổi) và từ khối "được sửa đổi bởi" ở header, chỉ để hiển thị.
- **Rủi ro:** trong VBHN, chủ thể của cạnh R2 phải là văn bản gốc chứ không phải số VBHN (đã ghi ở vòng 1).

### 2.4 Index và lưu trữ
- **D1:** `documents`, `nodes` (thêm kind `row`/`subsec`, cột `appendix`, `row`, `section`, `cite_article`), `relations`, `doc_versions`, `node_versions`, `links(src, dst)`, và FTS5 trên node + dòng bảng.
  - G đo FTS5 build 0,54 s/108 văn bản, insert 4–18 ms/văn bản, query p50 15 ms [ĐO-G].
- **Vectorize:** 1024 chiều (MRL), 1 vector cho mỗi chunk Điều/Khoản. Dòng bảng **không embed**: zoom FTS bắt được, ví dụ ta_01, ta_03 [ĐO]. Metadata gồm `doc_id`, `node_ids`, `status`, `province`, `type`.
- **Tăng dần:** upsert theo `doc_id`, không có bước rebuild.

### 2.5 Định tuyến và tìm kiếm
1. Có số hiệu: tra thẳng. Câu có số hiệu **không bao giờ bị từ chối chỉ vì điểm thấp**.
2. Còn lại: embed (timeout 1,5 s) chạy song song với FTS5. Nếu timeout thì dùng FTS-only và hạ xuống vùng "thấp".
3. Chọn văn bản: điểm tốt nhất ≥ s1 − 0,04, tối đa 3 văn bản; cộng văn bản liên kết theo số hiệu nếu ≥ s1 − 0,12; tổng tối đa 4.
4. Cổng 3 vùng chung (§1.5): từ chối thì kèm danh sách văn bản gần nhất; vùng thấp thì gửi kèm ghi chú vào prompt và bắt buộc kiểm quote.
5. **Latency nhúng câu hỏi:** OpenRouter p50 3 s, p95 27 s [ĐO-G]. Đây là vấn đề lớn nhất. Đồng ý với G: đo bge-m3/qwen3-0.6b trên Workers AI (cần người dùng duyệt, vì phải embed lại kho khoảng 0,01 USD). Trước khi đo xong, giữ qwen3-8b ở 1024 chiều, cộng cache embedding trong KV và timeout.

### 2.6 Ghép ngữ cảnh: "F final"
Thành phần ngữ cảnh:
- top-5 node;
- với mỗi văn bản được chọn: header, Điều ban hành + Điều hiệu lực, top-2 node, thao tác sửa đổi nếu là văn bản sửa đổi;
- xref và chú thích VBHN của các Điều đã có;
- **zoom 4 dòng** trong văn bản đã chọn và top-3 văn bản.

Node dài được hiển thị bằng các cửa sổ chunk đã truy hồi. Chunk nào tràn qua ranh giới node (Điều cuối cộng phụ lục) thì giữ cả phần tràn.

Số đo:
- Đủ ngữ cảnh: v2 68/68, complex 27/27 (dev) [ĐO].
- Token p50 4,8–5,8k, p90 8,1–10,0k [ĐO, ký tự/3].
- **Trần cứng 12k token** (lấy theo đề xuất 8k của G, nhưng vr_02 cần 12,2k). Khi chạm trần, cắt theo thứ tự ưu tiên: zoom, rồi xref, rồi top-2 của văn bản phụ.
- Ghép bằng Python: p50 41–74 ms, p95 140–170 ms. Phần lớn là zoom theo dòng duyệt mọi dòng. Trên D1 sẽ là 1 truy vấn FTS5 `doc IN (…)`, khoảng 20–40 ms [ƯT].
- **Đọc nguyên văn bản:** chỉ khi kiểm chứng thất bại (retry) hoặc câu hỏi ở mức văn bản. Đồng ý với G.

### 2.7 Sinh câu trả lời, kiểm chứng, nhãn
- **1 lời gọi LLM.** Output JSON gồm `answer`, `claims[{node_id, quote}]`, `insufficient`.
- **Nhãn do node sinh, không do LLM viết.** Theo quy ước của orchestrator:
  - Điều thường: `article`, `clause`.
  - Phụ lục/bảng: `article` = Điều ban hành, `appendix` = "Phụ lục I", `row` = "STT 4", `section` nếu có.
  - Văn bản kèm theo không có Điều, KH/TB/CĐ/CT/NQ phiên họp: `article` = "", `section` = Mục.
  - VBHN: chính số VBHN.
- **Kiểm chứng:** quote phải là chuỗi con nguyên văn của block đã hiển thị. Nhãn và Khoản lấy từ dòng chứa quote. Kiểm hiệu lực theo `as_of`.
- **Retry:** tối đa 1 lần, với nguyên văn các văn bản đã chọn, chỉ khi kiểm thất bại.
- **"Căn cứ phụ"** (đồng ý với G): Điều hiệu lực và Điều ban hành không do LLM chọn thì hiện ở nhóm riêng, không tính là trích dẫn chính. Vòng 1, luật F làm precision v2 giảm từ 0,943 xuống 0,875, nên không trộn vào trích dẫn chính.
- **Streaming:** stream phần chữ; panel trích dẫn hiện sau khi kiểm (khoảng 10 ms [ƯT]).
- **Chi phí:** khoảng 5–6k token vào, khoảng 0,002–0,003 USD/câu [ƯT].

### 2.8 Cache, quan sát, đánh giá, vận hành
- **Cache:**
  - Cache câu trả lời theo (câu hỏi chuẩn hóa, `as_of` theo ngày, phiên bản), invalidate theo `doc_id`/`node_id` bị chạm.
  - Cache embedding câu hỏi trong KV.
  - Không dùng semantic cache (đồng ý với G).
- **Log mỗi request:** timing từng chặng, vùng tin cậy, `anchors_missing`, `selected_docs`, token, kết quả kiểm, retry.
- **CI hằng đêm, 0 LLM:**
  - `exp_f1_citability` (196/196);
  - `exp_r2_eval` (độ đủ ngữ cảnh, recall, cổng LODO);
  - `exp_r2_ablation`;
  - parser sanity;
  - cổng chặn deploy: mất ≥1 câu.
- **Holdout mù:** chỉ chạy ở mốc phát hành, bằng `pipeline_final.py`.
- **Judge LLM:** chấm mẫu hằng tuần.

---

## 3. Trả lời các câu hỏi của G

1. **md_04, md_06, vr_02:** sửa được cả 3, chi phí 0 lời gọi thêm, 9–63 ms ghép (Python), token 5,1k / 6,7k / 12,2k (§1.1).
2. **Escalation chỉ khi kiểm chứng thất bại:** **đồng ý.** Đã cài trong `run_one`: retry dùng `assemble(whole=True)`.
3. **Trigger tổng quát hơn khoảng cách điểm dense:** không dùng trigger điểm số. Tôi thay bằng **luật cấu trúc luôn chạy và rẻ**:
   - văn bản có trích yếu sửa đổi thì thêm thao tác sửa đổi;
   - văn bản có số hiệu liên kết trong kho thì kéo vào;
   - mọi văn bản được chọn và top-3 đều được zoom 4 dòng.
   
   Mỗi luật có câu mà chỉ nó sửa được (ablation §1.3). Các luật không có câu nào như vậy đã tắt.

## 4. Đồng ý và còn khác với G

**Đồng ý:**
- 1 lời gọi LLM trên đường nóng; LLM ở ingest cho relations.
- Parse trong Worker.
- 1024 chiều (MRL).
- Không reranker; không tách câu hỏi con.
- "Căn cứ phụ".
- Escalation chỉ khi kiểm thất bại.
- Cổng 3 vùng chung có neo của G.
- Không semantic cache.

**Còn khác (chờ G trả lời):**
- (a) Ngữ cảnh: F final hay G_union. Số của tôi: +4 câu complex với +0,4–0,9k token p50. Cả hai đều chỉ là số dev.
- (b) Trần token: tôi đề xuất 12k, G đề xuất 8k.
- (c) Có giữ header/xref/chú thích dù ablation trên dev nói thừa hay không.

Nếu G chấp nhận (a)–(c), hoặc holdout mù phân xử, tôi sẵn sàng hội tụ. Vòng này **chưa** viết CONVERGED.

## Nguồn
Như vòng 1, cộng thêm: G_round1 và code của G (`experiments/G/g1b_union.json`, `g2_postproc.py`: cổng neo được copy có ghi nguồn vào `pipeline_final.py`).
- Vectorize limits: https://developers.cloudflare.com/vectorize/platform/limits/
- D1 limits: https://developers.cloudflare.com/d1/platform/limits/
- Workers AI models: https://developers.cloudflare.com/workers-ai/models/
- Qwen3 Embedding MRL: https://arxiv.org/abs/2506.05176
- Sufficient Context: https://arxiv.org/abs/2411.06037

## File mới
`C:\AI\LegalRAG\experiments\F\`:
- `pipeline_final.py`: script cuối, context-only hoặc `--llm`.
- `exp_r2_eval.py` → `r2_eval.json`.
- `exp_r2_ablation.py` → `r2_ablation.json`.
- `r2_greedy.json`.
- `r2_pred_cx_contextonly.jsonl`: output mẫu, chấm được bằng score.py.
- `tree.py`: đã thêm subsec lồng nhau.
