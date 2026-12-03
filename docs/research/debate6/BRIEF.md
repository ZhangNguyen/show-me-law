# Debate 6: dùng Jev (decision model) để tăng tốc độ và độ chính xác

Ngày 2026-12-02. Có 3 bên A, B, C, mỗi bên là Opus 5.5 effort high. Debate kéo dài **2 vòng**. Sau đó điều phối chấm mù một lần trên holdout6.

## Câu hỏi của người dùng
Có áp dụng Jev được không, để vừa nhanh hơn vừa chính xác hơn? Thứ tự ưu tiên giữ như debate 5: **Perf trước**, sau đó mới tới cost và time.

## Jev là gì
Nguồn: https://openrouter.ai/docs/guides/community/jev và https://openrouter.ai/docs/guides/features/decisions.

- Jev là "decision model" của TypeSafe, gọi qua OpenRouter Decisions API `POST /api/alpha/decisions`. **Jev không sinh văn bản.** Nó trả về nhãn kèm xác suất.
  - Ba kiểu câu hỏi: `noul` (xác suất có/không), `choice` (chọn một nhãn tự đặt trong `criteria`), `score` (thang bậc).
  - Mỗi request gửi được nhiều câu hỏi cùng lúc.
- Đang ghim bản `typesafe/jev-1.14` (snapshot 20261014). Ngưỡng hiệu chỉnh theo từng phiên bản.
- Giá 0,042 USD trên 1 triệu token input, output không mất tiền. Context 262k token, nhưng **trên khoảng 32 KB text thì Jev chạy chế độ long-context, chậm hơn và kém chính xác hơn** (theo tài liệu).
- **Số đo của điều phối:** gọi từ máy này (Việt Nam), 404 token mất 0,87–1,20 s mỗi lần, tốn 1,7e-5 USD. Gọi lại cùng input thì ra cùng xác suất, tức là có vẻ tất định.
- Tài liệu không công bố độ trễ hay độ chính xác. Một cookbook của TypeSafe ghi rerank văn bản pháp lý top-1 tăng từ 5% lên 18%, số này chưa được kiểm.
- Không dùng **Jev Router** (`typesafe/jev-router`, tự chọn model sinh theo từng câu): model thay đổi theo câu thì không tái lập được kết quả, và chi phí đã sát trần.

## Baseline = K1 (cấu hình v1 đã chốt)
- K1 = M2-A-final + P2 + R. Runner: `experiments/D5/final/` (`final_core.py`, `CONFIGS["K1"]`), sha256 lưu ở `FROZEN_d5.json`.
- Kết quả holdout5: Perf 8,73 so với base 8,15; khoảng 0,00288 USD/câu; p50 3,86 s, p95 7,25 s; chữ đầu p50 2,58 s [ƯT]. Khoảng 15% câu chạy lượt 2.
- Đọc `docs/research/11_debate5_result.md` và `debate5/*`.
- **Dữ liệu có sẵn, không tốn LLM:** `experiments/D5/final/runs/{base,K1}_s{0,1}_{dev4,holdout3,holdout4,holdout5}.jsonl` cùng `.judge_sol.json`. Các file này có cờ lượt 2, abstain, trích dẫn, điểm J từng câu. Có thể dùng làm nhãn để hiệu chỉnh Jev mà không gọi LLM.
- Phần ngữ cảnh lượt 1 và lượt 2 dựng lại được 0-LLM bằng `final_core.py`.

## Chỗ có thể áp dụng Jev (giả thuyết, các bên được đề xuất hướng khác)
1. **Quyết định sớm có chạy lượt 2 không.** Hỏi Jev `noul` "ngữ cảnh lượt 1 có đủ trả lời không". Nếu không đủ, chạy lượt 2 ngay hoặc song song với lượt 1, thay vì chờ LLM từ chối. Mục tiêu là giảm p95, và có thể bắt thêm cả những câu LLM trả lời sai mà không từ chối.
2. **Chọn văn bản / Điều** cho multi_doc và multi_hop bằng `choice`/`score` (rerank). Trước đây Cohere rerank làm chậm thêm 2,15 s mà không cải thiện rõ.
3. **Quyết định trả lời hay từ chối**, hoặc kiểm câu trả lời có căn cứ không, để thay hoặc bổ sung cho cổng s1, verify v3 và P2.

Mốc cần vượt: độ dài câu hỏi chỉ đạt AUC 0,68–0,70 khi dự đoán câu "thiếu ngữ cảnh" (báo cáo 10). Một gate dùng Jev phải vượt rõ mức này.

## Độ trễ: Jev nằm trên đường đi của request
- Ràng buộc chữ đầu tiên là p50 ≤ base(K1) + 0,10 s [ƯT]. Nếu gọi Jev **tuần tự trước** LLM thì thêm khoảng 1 s, tức là vi phạm ngay.
- Vì vậy phương án phải gọi Jev **song song** (cùng lúc với lượt 1, hoặc trong lúc LLM đang stream), hoặc chỉ gọi ở nhánh vốn đã chậm.
- Mô hình độ trễ phải cộng thời gian Jev **đo thật**, lấy từ ledger. Không lấy được thì phải ghi rõ là [ƯT].

## Phân vai khởi đầu (đổi hướng được nếu có bằng chứng)
- **A (gate và độ trễ):** hướng 1. Tìm câu hỏi/criteria cho Jev, hiệu chỉnh ngưỡng trên dev bằng nhãn sẵn có, thiết kế cách gọi song song, mô hình p50/p95/chữ đầu.
- **B (truy hồi):** hướng 2. Jev chọn văn bản thứ hai cho multi_doc, chọn Điều, rerank. Đo recall@k đủ ngữ cảnh 0-LLM trước, LLM sau.
- **C (sinh câu trả lời và kiểm toán):** hướng 3. Jev quyết định trả lời hay từ chối, kiểm câu có căn cứ, xử lý câu không có đáp án. Đồng thời soi số đo của A và B: overfit, SE, nhãn rò rỉ, chi phí Jev có tính đủ không.

## Dữ liệu
- **dev6 = dev5 + holdout5** (401 câu). Tất cả đều đã bị nhìn: dùng để thiết kế và hiệu chỉnh.
- Chấm quyết định trên **holdout6**, bộ đề mù mới do một agent độc lập đang viết. Các bên **không** mở `data/eval/holdout6*`.
- Khi hiệu chỉnh ngưỡng thì chia theo bộ: ví dụ hiệu chỉnh trên dev4 + holdout3 và kiểm trên holdout4 + holdout5. Báo cả hai số.

## Ngân sách OpenRouter (rất hạn chế: tài khoản còn khoảng 0,074 USD)
- **Chỉ được gọi Jev**, và chỉ qua `C:\LegalRAG\experiments\D6\common\jev.py`, mỗi bên dùng cache và ledger riêng trong thư mục của mình.
  - Ví dụ: `Jev(cache="C:/LegalRAG/experiments/D6/A/jev_cache.json", ledger="C:/LegalRAG/experiments/D6/A/jev_ledger.jsonl", cap_usd=0.015)`.
  - **Mức trần: A 0,015 USD, B 0,015 USD, C 0,010 USD.** Client tự dừng khi chạm trần, hoặc khi số dư tài khoản xuống dưới 0,03 USD (phần để dành cho lượt chấm holdout6).
- Không gọi model OpenRouter nào khác. Không dùng jev-router. LLM sinh câu trả lời và judge vẫn qua codex (`gpt-6-luna` / `gpt-6.1-sol`, 0 USD).
- Tính nhanh: ngữ cảnh khoảng 6.000 token thì mỗi lần gọi tốn khoảng 0,00025 USD, nên 0,015 USD chỉ đủ khoảng 60 lần. **Hãy rút gọn state** (chỉ câu hỏi + các slice đầu, hoặc tiêu đề Điều) và gộp nhiều câu hỏi vào một request. Thử trước trên mẫu nhỏ, chỉ chạy diện rộng với ứng viên nghiêm túc.
- Mọi lần gọi Jev đều được ghi vào ledger. Báo cáo cuối phải ghi tổng chi.

## Luật cứng (giữ từ debate 5)
- TUYỆT ĐỐI không đọc, grep, liệt kê hay tham chiếu `C:\AI\RAG`. Không đọc `docs/research/04_method_debate.md`.
- Không sửa `experiments/H/`, `experiments/H2/`, `experiments/D5/`. Mỗi bên làm trong `C:\LegalRAG\experiments\D6\<A|B|C>\`, copy code nếu cần. Phải tái tạo đúng số K1 trước khi so.
- LLM qua codex: tối đa **3 luồng song song mỗi bên**. Mỗi bên dùng cache LLM và cache embedding riêng (cache dùng chung từng bị hỏng do ghi đồng thời). Không ghi vào cache của H, H2, D5. Embedding qua Ollama `bge-m3` (`http://127.0.0.1:11434`).
- Python: `C:\LegalRAG\experiments\C\.venv\Scripts\python.exe`, đặt `PYTHONIOENCODING=utf-8`. Máy vừa bị thiếu RAM: **không chạy quá 1 tiến trình nặng mỗi bên**, và không để tiến trình chạy nền sót lại.
- Không viết code app, không commit git, không ghi secret ra file.
- Mỗi con số phải ghi **[ĐO]** hay **[ƯT]**, kèm SE khi so cặp (paired, 2 mẫu luna). Chỉ gọi LLM cho câu có ngữ cảnh hoặc prompt thay đổi.
- Báo riêng: câu có đáp án và không có đáp án; câu đã soi và câu chưa soi; số biến thể đã thử.

## Ràng buộc cứng [ƯT] (`experiments/H2/rubric.py` + thời gian Jev đo thật)
≤ 0,003 USD/câu, **có tính tiền Jev**; p50 ≤ 5 s; p95 ≤ 10 s; chữ đầu p50 ≤ K1 + 0,10 s. Vi phạm là bị loại.
Luật thắng khi chấm mù: ΔPerf so với K1 > 2SE (paired, 2 mẫu) và qua mọi ràng buộc cứng. Nếu Perf hòa (|Δ| ≤ 2SE) thì ứng viên thắng khi **p95 hoặc chi phí giảm rõ** mà Perf không giảm quá 1SE.

## Hai vòng
- **Vòng 1:** chẩn đoán, đề xuất, đo trên dev6 (0-LLM và Jev trước, LLM chỉ cho ứng viên nghiêm túc). Ghi `docs/research/debate6/<X>_round1.md`.
- **Vòng 2:** đọc vòng 1 của hai bên kia, phản biện có số liệu, gộp ý, rồi **hội tụ**: tối đa 2 cấu hình đóng băng để chấm trên holdout6. Ghi `<X>_round2.md`.
  - **B** viết runner `experiments/D6/final/` dựa trên bản sao của `D5/final`. Runner chạy được K1 và các ứng viên. Nó từ chối `holdout6` nếu không có cờ `--final`, và ghi sha256 của code + cfg vào `FROZEN_d6.json`.
  - **C** viết `docs/research/debate6/PREREG_holdout6.md` (cấu hình, hash, luật thắng, số mẫu, cách chấm lại, chi phí Jev) và kiểm runner tái tạo đúng số trên dev.
  - **A** kiểm độc lập mô hình độ trễ và chi phí của ứng viên.
  - Ghi rõ CONVERGED, hoặc nêu điểm còn bất đồng. Nếu không ứng viên Jev nào đáng chấm thì **ghi thẳng như vậy**. "Không dùng Jev" là một kết luận hợp lệ.

## Ghi kết quả
Mọi kết quả đo, kể cả phương án bị loại, đều thêm một dòng vào `C:\LegalRAG\docs\research\RESULTS_LOG.md`: ngày, thí nghiệm, số chính [ĐO]/[ƯT], nguồn. Người dùng dùng file này cho CV.

## Liên lạc
Chỉ gửi **một báo cáo cuối mỗi vòng**: 10–15 dòng gồm kết quả chính, chi phí Jev đã tiêu, và đường dẫn file. Không gửi báo cáo tạm.

## Vòng 2 (điều phối chốt ngày 2026-12-02, sau vòng 1)
**Kết quả vòng 1 [ĐO trên dev6, toàn bộ đã soi]:** cả 3 bên đều kết luận "chưa có ứng viên Jev nào đáng chấm".
- **A:** Jev đoán câu cần lượt 2 với AUC 0,857, cao hơn s1 (0,708). State gồm câu hỏi + 160 ký tự đầu mỗi khối, khoảng 1300 token, tốn khoảng 5,9e-5 USD/câu. Độ trễ p50 0,85 s.
  - Nếu chạy lượt 2 song song theo gate thì p95 trên h4+h5 giảm từ 7,25 xuống 5,5–6,8 s, nhưng chi phí lên 0,00304–0,00348 USD, **vượt trần**.
  - Muốn khả thi thì phải tiết kiệm được ≥ 0,0007 USD/câu ở chỗ khác.
- **B:** Jev chọn văn bản tốt ngang RRF (AUC 0,989 so với 0,982). Jev chọn Điều tốt hơn dense ở câu thiếu ngữ cảnh (top-2 đúng 21/31 so với 13/31), nhưng chỉ làm đủ ngữ cảnh thêm 4/19 câu.
  - Trần lợi ích của truy hồi: phần Điều thiếu tối đa +0,27 Perf. **Phần mất lớn nhất (0,56) nằm ở những câu đã đủ ngữ cảnh.**
- **C:** trần lợi ích của quyết định trả lời/từ chối chỉ +0,18 trên holdout5, nhỏ hơn 2SE. Jev phát hiện câu trả lời yếu với AUC 0,54–0,65, không đạt.
  - Điểm kiểm toán: nhãn lượt 2 ở câu có đáp án chỉ có 25 câu; nhãn J<2 nhiễu 32–37%; độ dài câu hỏi tách được câu không có đáp án với AUC 0,977, đây là **dấu vết của người viết đề**.
- Đã chi cho Jev: A 0,0074, B 0,0071, C 0,0055 USD.

**Câu hỏi của vòng 2: có tổ hợp nào làm Jev thành có lợi không? Nếu không, kết luận dứt khoát.**
1. **Giải phóng ngân sách để chạy lượt 2 song song (A + B):**
   - Có cắt được token ngữ cảnh lượt 1 (slice, ngân sách token, số khối) hoặc token prompt mà Perf không giảm quá 1SE không? Mục tiêu tiết kiệm ≥ 0,0007 USD/câu. Đo bằng 0-LLM (đủ ngữ cảnh) trước, LLM sau.
   - Gộp gate của A và câu hỏi chọn Điều của B vào **một** request Jev.
   - Nếu dùng được một tín hiệu rẻ để quyết định có gọi Jev hay không thì gọi Jev chỉ cho một phần câu.
2. **Chất lượng sinh ở câu đã đủ ngữ cảnh (C, phần mất 0,56):** soi câu J<2 nhưng đủ ngữ cảnh. Kiểm xem Jev, khi dùng `choice` "Điều nào trả lời trực tiếp" để **sắp lại thứ tự khối trong prompt** (không tăng token), có giúp không.
   - Lưu ý: chỉ chạy LLM khi tín hiệu 0-LLM đủ mạnh.
3. **Chi phí và độ trễ phải tính theo đúng mô hình của rubric**, cộng thêm Jev đo thật. Ghi rõ rằng độ trễ Jev từ Workers chưa đo.

**Hội tụ cuối vòng 2:**
- Nếu có ứng viên đạt cả hai điều kiện thì đóng băng tối đa 2 cấu hình:
  - (a) Δ dự báo dương trên phần kiểm chéo, hoặc Perf ngang K1 nhưng p95 giảm rõ;
  - (b) qua mọi ràng buộc cứng [ƯT].
- Phân việc khi đóng băng: B viết runner `D6/final`, C viết `PREREG_holdout6.md`, A kiểm chi phí và độ trễ.
- Nếu không có ứng viên nào: ghi **"Không dùng Jev"**, kèm lý do định lượng. Khi đó điều phối chạy holdout6 chỉ để xác nhận K1 so với base trên dữ liệu mới. C vẫn viết PREREG cho lượt xác nhận này, và B chuẩn bị runner hỗ trợ `holdout6`.
- Ngân sách Jev còn lại của mỗi bên giữ như trần cũ. Mức sàn toàn cục 0,03 USD vẫn áp dụng.

### Sửa ràng buộc theo người dùng (2026-12-02, khi vòng 2 đang chạy)
Người dùng: "tăng trần chi phí lên, miễn kết quả tốt và tốc độ trước". Từ giờ thứ tự ưu tiên là **Perf, rồi tốc độ (p50/p95/chữ đầu), rồi chi phí**.
- **Trần chi phí nâng từ 0,003 lên 0,005 USD/câu [ƯT]**, đã tính cả tiền Jev. Các ràng buộc khác giữ nguyên: p50 ≤ 5 s, p95 ≤ 10 s, chữ đầu p50 ≤ K1 + 0,10 s.
- Các phương án đã loại ở vòng 1 vì vượt 0,003 phải được **xét lại** theo trần mới. Ví dụ: gate song song của A, chạy lượt 2 sớm khi Jev thấy thiếu Điều (B).
- Luật thắng: ΔPerf > 2SE, **hoặc** Perf hòa (|Δ| ≤ 2SE, không giảm quá 1SE) và p95 giảm rõ. Chi phí chỉ dùng để phân xử khi hai ứng viên ngang nhau cả về Perf lẫn tốc độ.
- Ngân sách gọi Jev trong lúc thí nghiệm **không đổi**: số dư khoảng 0,054 USD, sàn 0,03 USD.
