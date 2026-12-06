"""Chấm phần tất định của experiments/B25/out.jsonl: trích đúng văn bản/Điều/Khoản so với expected_context_refs.
KHÔNG chấm nội dung câu trả lời (phần đó đọc tay, ghi vào RESULTS_LOG). Chạy từ gốc dự án: python experiments/B25/score25.py
"""
import io, os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "scripts", "eval"))
from score import score_item

gold = {}
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "eval", "legal_benchmark_25.jsonl")
for l in io.open(src, encoding="utf-8"):
    if l.strip(): g = json.loads(l); gold[g["id"]] = g["expected_context_refs"]
rows = [json.loads(l) for l in io.open(os.path.join(HERE, "out.jsonl"), encoding="utf-8") if l.strip()]
keys = ["cite_doc_any", "cite_doc_art_cov", "cite_doc_art_cl_cov"]
ok = [r for r in rows if r.get("final")]
print(f"{len(rows)} câu, {len(ok)} có kết quả, {len(rows) - len(ok)} lỗi, {sum(1 for r in ok if r['final'].get('abstain'))} từ chối")
res = [(r, score_item(gold[r["id"]], r["final"]["cited_refs"], [], [1])) for r in ok if gold.get(r["id"]) and not r["final"].get("abstain")]
for k in keys: print(f"{k:22s} {sum(s[k] for _, s in res) / (len(res) or 1):.3f}  (n={len(res)})")
ms = sorted(r["ms"] for r in rows)
if ms: print(f"thời gian cục bộ p50 {ms[len(ms)//2]} ms, lớn nhất {ms[-1]} ms (gồm cả mạng từ máy bạn, KHÔNG phải số đo bản deploy)")
