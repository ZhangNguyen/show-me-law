# 09. So sánh model embedding (qwen3-0.6b, bge-m3, qwen3-8b)

Ngày đo: 2026-11-30. Toàn bộ là **ĐO THẬT** và không gọi LLM, trừ những chỗ ghi [ƯT]. Chi phí 0 USD.
- Script: `experiments/H/runs/emb_k20/emb_eval.py`, `k_sweep.py`, `charts.py`.
- Kết quả thô: `emb_eval.json`, `k_sweep.json`.

## Câu hỏi cần trả lời

Kho hiện dùng qwen3-embedding-0.6b, model có trên Workers AI. Đổi sang model mạnh hơn có lấy đúng Điều tốt hơn không? Nếu có thì đánh đổi bằng token và độ trễ là bao nhiêu?

## Thiết lập

- **Kho:** 108 văn bản, 2.060 chunk. Mỗi chunk là một Điều hoặc một cửa sổ ≤1.500 ký tự trong Điều. Cùng một danh sách chunk cho mọi model.
- **Model:**
  - `qwen3-embedding-0.6b` qua Ollama (Workers AI có `@cf/qwen/qwen3-embedding-0.6b`).
  - `bge-m3` qua Ollama (Workers AI có `@cf/baai/bge-m3`).
  - `qwen3-embedding-8b`: vector kho lấy từ OpenRouter, cắt về 1.024 chiều vì Vectorize giới hạn 1.024 chiều.
    - Câu hỏi embed bằng Ollama local trên iGPU Radeon 780M qua Vulkan.
    - Đã kiểm tra bản local khớp bản API: cosine với câu hỏi trung bình 0,986 (thấp nhất 0,970); với 64 chunk đầu là 0,989.
    - Trên dev4, recall của bản local gần trùng bản API: @5 là 138 so với 139, @20 là 154 so với 154.
- **Bộ câu hỏi:**
  - dev4: 161 câu có đáp án, gồm v2, complex, holdout và holdout2.
  - holdout3: 42 câu có đáp án. Bộ này viết mù, nhưng đã được dùng để chấm debate 4.
- **Thước đo:**
  - **Recall@k (chỉ dense):** câu được tính đúng nếu top-k Điều do embedding xếp hạng chứa **mọi** đoạn đáp án gold. Câu cần 2 Điều trở lên thì không thể đúng ở k=1.
  - **Độ đủ ngữ cảnh (pipeline M2-A-final):** ngữ cảnh thật gửi cho LLM chứa mọi đoạn gold. Pipeline có BM25, Điều hiệu lực, dẫn chiếu và đọc văn bản ngắn nguyên văn. "K hiện tại" nghĩa là 5 Điều cho văn bản đầu và 1 Điều cho mỗi văn bản phụ; "K20" là 20 và 5.
  - **Token:** số ký tự của prompt chia 3.

## 1. Recall@k thuần của embedding

![Recall@k](img/emb_recall_at_k.svg)

| Model | dev4 @1 | @5 | @10 | @20 | holdout3 @1 | @5 | @10 | @20 |
|---|---|---|---|---|---|---|---|---|
| qwen3-0.6b | 73 | 125 | 142 | 147 | 7 | 29 | 38 | 41 |
| bge-m3 | 75 | 132 | 142 | 148 | 7 | 33 | 37 | 41 |
| qwen3-8b (câu hỏi local) | 85 | 138 | 149 | 154 | 7 | **36** | **41** | 41 |
| qwen3-8b (câu hỏi API) | 86 | 139 | 148 | 154 | — | — | — | — |

Mẫu số là 161 câu (dev4) và 42 câu (holdout3).

## 2. Pipeline: đánh đổi token và độ đủ ngữ cảnh

![Token vs đủ ngữ cảnh](img/emb_tokens_vs_sufficiency.svg)

| Model | K | dev4 đủ ngữ cảnh | dev4 token TB | holdout3 đủ ngữ cảnh | holdout3 token TB |
|---|---|---|---|---|---|
| qwen3-0.6b | hiện tại | 145/161 | 5,98k | 36/42 | 7,05k |
| qwen3-0.6b | K10 | 149/161 | 8,41k | 41/42 | 9,79k |
| qwen3-0.6b | K20 | 152/161 | 11,39k | 42/42 | 13,18k |
| bge-m3 | hiện tại | 146/161 | 6,47k | 39/42 | 7,66k |
| bge-m3 | K20 | 152/161 | 12,20k | 41/42 | 14,04k |
| qwen3-8b | hiện tại | 147/161 | 6,01k | **40/42** | **6,46k** |
| qwen3-8b | K20 | 152/161 | 11,42k | 42/42 | 12,93k |

## 3. Độ trễ embed 1 câu hỏi

![Độ trễ](img/emb_query_latency.svg)

| Model, nơi chạy | p50 | Nguồn |
|---|---|---|
| qwen3-8b, Ollama trên iGPU Radeon 780M (Vulkan) | 0,22 s (đã nạp sẵn; lần đầu nạp model 11,6 s) | đo 2026-11-30, n=3 |
| qwen3-0.6b, Ollama CPU | 0,33 s | `experiments/G/g5_local_embed.json` |
| bge-m3, Ollama CPU | 0,44 s | như trên |
| qwen3-8b, OpenRouter API | 3,35 s (p95 8,0 s) | `experiments/C/exp8_latency.json`, n=68 |
| Workers AI (0.6b hoặc bge-m3) | khoảng 0,15 s [ƯT] | chưa đo từ Worker thật |

Embed kho bằng 8b trên iGPU tốn khoảng 2–3 s/chunk vì chunk dài (trung vị 1.424 ký tự, p90 2.866). Ước tính 1,5–2 giờ cho toàn kho [ƯT].

## Kết luận

1. **Ở k=20, ba model gần như ngang nhau**: holdout3 đều 41/42, dev4 từ 147 đến 154. Lấy đủ rộng thì Điều đúng gần như luôn có trong danh sách.
2. **Ở k nhỏ, model mạnh mới tạo khác biệt.** Recall@5 trên holdout3: 8b đạt 36, bge-m3 đạt 33, 0.6b đạt 29. Lỗi chính của 0.6b là **tìm đúng văn bản nhưng xếp Điều đúng xuống dưới top-5**.
3. **Embedding mạnh giúp tiết kiệm token.** 8b với K hiện tại đạt 40/42 ở 6,5k token. Mức đó gần bằng 0.6b ở K20 (42/42) nhưng chỉ tốn khoảng một nửa số token.
4. **Lựa chọn triển khai:**
   - **bge-m3 trên Workers AI** là mặc định. Model này hơn 0.6b (39 so với 36/42, chỉ thêm 9% token) và chạy ngay trên Cloudflare.
   - 8b chỉ đáng dùng khi có máy chủ GPU riêng (0,22 s/câu). Cloudflare Containers chỉ có CPU, còn gọi API thì chậm 3–8 s.
5. **Lưu vector ở đâu không phải là vấn đề.** Vectorize hay Qdrant đều chỉ lưu vector. Mỗi câu hỏi vẫn phải được embed bằng đúng model đã dùng cho kho, và đó mới là chỗ quyết định độ trễ.

## Hạn chế

- Chưa có LLM chấm để xác nhận rằng "đủ ngữ cảnh hơn" sẽ thành "trả lời đúng hơn".
- holdout3 đã được dùng trong debate 4 nên không còn hoàn toàn mù. Số câu nhỏ (42): chênh 1 câu tương đương 2,4 điểm phần trăm.
- Vector bge-m3 và 0.6b sinh bằng Ollama. Trên Workers AI, số có thể lệch nhẹ.
- 8b chỉ đo ở 1.024 chiều, chưa đo 4.096 chiều.
- Chưa đo latency thật từ Cloudflare.

## Nguồn

- VN-MTEB (EACL 2026 Findings): https://arxiv.org/abs/2507.21500. Trong bảng 3, retrieval tiếng Việt: gte-Qwen2-7B đạt 46,05, bge-m3 đạt 39,84, Vietnamese_Embedding đạt 34,18.
- Qwen3 Embedding: https://arxiv.org/abs/2506.05176
- Workers AI bge-m3: https://developers.cloudflare.com/workers-ai/models/bge-m3/
- Workers AI qwen3-embedding-0.6b: https://developers.cloudflare.com/workers-ai/models/qwen3-embedding-0.6b/
