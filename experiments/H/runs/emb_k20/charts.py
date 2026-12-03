"""Static SVG charts for docs/research/09_embedding_comparison.md (no deps). Numbers = measured results in emb_eval.json,
k_sweep.json, G/g5_local_embed.json, C/exp8_latency.json and the 2026-11-30 Ollama GPU timing. Palette: dataviz default
categorical slots 1-3 (validator: PASS, contrast WARN -> every value is also in the doc tables)."""
import os
OUT = r"C:\LegalRAG\docs\research\img"; os.makedirs(OUT, exist_ok=True)
INK, INK2, GRID, BG = "#191919", "#666666", "#e5e5e5", "#ffffff"
COL = {"qwen3-0.6b": "#257de0", "bge-m3": "#f47230", "qwen3-8b": "#00b894"}
FONT = 'font-family="system-ui,-apple-system,Segoe UI,Roboto,sans-serif"'

def svg(w, h, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" {FONT} role="img" aria-label="{title}">'
            f'<title>{title}</title><rect width="{w}" height="{h}" fill="{BG}"/>{body}</svg>')

def text(x, y, s, size=12, color=INK, anchor="start", weight=400):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>'

def legend(x, y, names):
    out = ""
    for n in names:
        out += f'<rect x="{x}" y="{y - 9}" width="10" height="10" rx="2" fill="{COL[n]}"/>' + text(x + 15, y, n, 12, INK)
        x += 30 + 7 * len(n)
    return out

# ---- 1. recall@k (dense only), two panels: dev4 and holdout3 ----
RECALL = {"dev4 (161 câu)"  # 8b row = local query embeddings; API-query run on dev4: 86/139/148/154: (161, {"qwen3-0.6b": [73, 125, 142, 147], "bge-m3": [75, 132, 142, 148], "qwen3-8b": [85, 138, 149, 154]}),
          "holdout3 (42 câu)": (42, {"qwen3-0.6b": [7, 29, 38, 41], "bge-m3": [7, 33, 37, 41], "qwen3-8b": [7, 36, 41, 41]})}
KS = [1, 5, 10, 20]
W, Hh, pw, ph, top, left = 760, 360, 300, 230, 70, 60
b = text(20, 26, "Recall@k của embedding (chỉ dense, cấp Điều)", 16, INK, weight=600)
b += text(20, 46, "Tỉ lệ câu mà top-k Điều chứa đủ đoạn đáp án gold", 12, INK2) + legend(430, 30, list(COL))
for p, (name, (n, series)) in enumerate(RECALL.items()):
    ox = left + p * (pw + 70)
    b += text(ox, top - 6, name, 13, INK, weight=600)
    for v in (0, 25, 50, 75, 100):
        y = top + ph - v / 100 * ph
        b += f'<line x1="{ox}" x2="{ox + pw}" y1="{y}" y2="{y}" stroke="{GRID}" stroke-width="1"/>' + text(ox - 6, y + 4, f"{v}%", 11, INK2, "end")
    xs = [ox + 15 + i * (pw - 30) / 3 for i in range(4)]
    for x, k in zip(xs, KS): b += text(x, top + ph + 18, f"k={k}", 11, INK2, "middle")
    for m, vals in series.items():
        pts = [(x, top + ph - v / n * ph) for x, v in zip(xs, vals)]
        b += f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" stroke="{COL[m]}" stroke-width="2"/>'
        for (x, y), v in zip(pts, vals):
            b += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{COL[m]}" stroke="{BG}" stroke-width="2"><title>{m}, {name}: {v}/{n} ({v / n:.0%})</title></circle>'
b += text(20, Hh - 12, "qwen3-8b: corpus từ API, câu hỏi embed bằng Ollama local (cos với API 0,986). Đo 0 LLM, 2026-11-30.", 11, INK2)
open(os.path.join(OUT, "emb_recall_at_k.svg"), "w", encoding="utf-8").write(svg(W, Hh, b, "Recall@k của các model embedding"))

# ---- 2. holdout3: context sufficiency vs prompt tokens (pipeline M2) ----
PTS = [("qwen3-0.6b", "K hiện tại", 7048, 36), ("qwen3-0.6b", "K10", 9790, 41), ("qwen3-0.6b", "K20", 13184, 42),
       ("bge-m3", "K hiện tại", 7663, 39), ("bge-m3", "K20", 14037, 41),
       ("qwen3-8b", "K hiện tại", 6455, 40), ("qwen3-8b", "K20", 12934, 42)]
W, Hh, left, top, pw, ph = 760, 420, 70, 90, 640, 260
x0, x1, y0, y1 = 6000, 15000, 80, 101
X = lambda t: left + (t - x0) / (x1 - x0) * pw
Y = lambda s: top + ph - (s / 42 * 100 - y0) / (y1 - y0) * ph
b = text(20, 26, "Đánh đổi token ↔ độ đủ ngữ cảnh (holdout3, pipeline M2)", 16, INK, weight=600)
b += text(20, 46, "Càng lên trên-trái càng tốt: đủ ngữ cảnh hơn với ít token hơn", 12, INK2) + legend(20, 70, list(COL))
for v in (80, 85, 90, 95, 100):
    y = top + ph - (v - y0) / (y1 - y0) * ph
    b += f'<line x1="{left}" x2="{left + pw}" y1="{y}" y2="{y}" stroke="{GRID}"/>' + text(left - 6, y + 4, f"{v}%", 11, INK2, "end")
for t in range(6000, 15001, 2000): b += text(X(t), top + ph + 18, f"{t / 1000:.0f}k", 11, INK2, "middle")
b += text(left + pw / 2, top + ph + 38, "Token vào trung bình / câu", 12, INK2, "middle")
for m in COL:
    pts = [(X(t), Y(s)) for mm, _, t, s in PTS if mm == m]
    b += f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" stroke="{COL[m]}" stroke-width="1.5" stroke-dasharray="4 3"/>'
OFF = {("qwen3-8b", "K20"): -14, ("qwen3-0.6b", "K20"): 18, ("bge-m3", "K20"): 18, ("qwen3-0.6b", "K hiện tại"): 18,
       ("qwen3-8b", "K hiện tại"): 18, ("bge-m3", "K hiện tại"): 18, ("qwen3-0.6b", "K10"): 18}
for m, lab, t, s in PTS:
    x, y = X(t), Y(s)
    b += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{COL[m]}" stroke="{BG}" stroke-width="2"><title>{m} {lab}: {s}/42, {t} token</title></circle>'
    b += text(x + 8, y + OFF.get((m, lab), -8), f"{m} {lab}: {s}/42", 11, INK)
open(os.path.join(OUT, "emb_tokens_vs_sufficiency.svg"), "w", encoding="utf-8").write(svg(W, Hh, b, "Token và độ đủ ngữ cảnh"))

# ---- 3. query-embedding latency (single query, measured) ----
LAT = [("qwen3-8b", "qwen3-8b · Ollama GPU (Radeon 780M, Vulkan)", 0.22, None),
       ("qwen3-0.6b", "qwen3-0.6b · Ollama CPU", 0.332, None),
       ("bge-m3", "bge-m3 · Ollama CPU", 0.437, None),
       ("qwen3-8b", "qwen3-8b · OpenRouter API (p50, vạch = p95)", 3.345, 8.017)]
W, Hh, left, top, pw, rh = 760, 270, 300, 70, 320, 44
X = lambda s: left + s / 8 * pw
b = text(20, 26, "Độ trễ embed 1 câu hỏi (đo thật, máy dev)", 16, INK, weight=600)
b += text(20, 46, "Workers AI (~0,15 s) chưa đo nên không vẽ", 12, INK2)
for s in range(0, 10, 2):
    b += f'<line x1="{X(s)}" x2="{X(s)}" y1="{top - 6}" y2="{top + rh * len(LAT)}" stroke="{GRID}"/>' + text(X(s), top + rh * len(LAT) + 16, f"{s} s", 11, INK2, "middle")
for i, (m, lab, p50, p95) in enumerate(LAT):
    y = top + i * rh
    b += text(left - 10, y + 20, lab, 12, INK, "end")
    b += f'<rect x="{left}" y="{y + 8}" width="{max(X(p50) - left, 2):.1f}" height="18" rx="4" fill="{COL[m]}"><title>{lab}: {p50} s</title></rect>'
    if p95: b += f'<line x1="{X(p50):.1f}" x2="{X(p95):.1f}" y1="{y + 17}" y2="{y + 17}" stroke="{INK2}" stroke-width="2"/><line x1="{X(p95):.1f}" x2="{X(p95):.1f}" y1="{y + 10}" y2="{y + 24}" stroke="{INK2}" stroke-width="2"/>'
    b += text((X(p95) if p95 else X(p50)) + 8, y + 21, f"{p50:.2f} s" + (f" (p95 {p95:.1f} s)" if p95 else ""), 12, INK)
open(os.path.join(OUT, "emb_query_latency.svg"), "w", encoding="utf-8").write(svg(W, Hh, b, "Độ trễ embed câu hỏi"))
print("ok")
