"""Precision / Recall / F1 của phần trích dẫn trên hai bộ (dev 40 từ worker/test/m4.json, bộ 25 từ experiments/B25/out.jsonl),
cộng độ chính xác từ chối. Dùng đúng cách chuẩn hóa và khớp của scripts/eval/score.py. Chạy từ gốc dự án: python experiments/EVAL/metrics.py
Mức "văn bản": khóa = số hiệu. Mức "văn bản + Điều": khóa = (số hiệu, Điều). Gold và trích dẫn đều bỏ trùng trước khi đếm.
  Recall    = số mục gold được trích / số mục gold (mỗi câu một giá trị, rồi lấy trung bình: macro)
  Precision = số mục đã trích khớp một mục gold / số mục đã trích
Lưu ý: gold chỉ liệt kê vài mục, hệ thống trích thêm mục đúng nhưng không có trong gold vẫn bị tính là sai, nên Precision là mức thấp nhất.
"""
import io, os, sys, json, glob
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "scripts", "eval"))
from score import _key, _match, _targets

def prf(gold_refs, cited, lvl):
    gk = _targets([_key(r) for r in gold_refs], lvl)
    ck = _targets([_key(r) for r in cited], lvl)
    rec = sum(any(_match(g, c, lvl) for c in ck) for g in gk) / len(gk)
    pre = sum(any(_match(g, c, lvl) for g in gk) for c in ck) / len(ck) if ck else 0.0
    f1 = 2 * pre * rec / (pre + rec) if pre + rec else 0.0
    return pre, rec, f1

gold = {}
for f in glob.glob(os.path.join(ROOT, "data", "eval", "*.jsonl")):
    s = os.path.basename(f)[:-6]
    for l in io.open(f, encoding="utf-8"):
        if l.strip(): g = json.loads(l); gold[(s, g["id"])] = g

d = json.load(io.open(os.path.join(ROOT, "worker", "test", "m4.json"), encoding="utf-8"))
_rp = os.path.join(ROOT, "experiments", "EVAL", "retry3_out.jsonl")  # 3 câu bị cắt vì CPU gói Free, chạy lại cục bộ 2026-12-06
retry = {json.loads(l)["id"]: json.loads(l).get("final") for l in io.open(_rp, encoding="utf-8") if l.strip()} if os.path.exists(_rp) else {}
dev = [(gold[(r["set"], r["id"])]["expected_context_refs"], r.get("final") or retry.get(r["id"])) for r in d["rows"] if r["tag"] == "luna"]
b25g = {json.loads(l)["id"]: json.loads(l)["expected_context_refs"] for l in io.open(os.path.join(ROOT, "data", "eval", "legal_benchmark_25.jsonl"), encoding="utf-8") if l.strip()}
b25 = [(b25g[r["id"]], r.get("final")) for r in (json.loads(l) for l in io.open(os.path.join(ROOT, "experiments", "B25", "out.jsonl"), encoding="utf-8") if l.strip())]

def report(name, items):
    ans = [(g, f) for g, f in items if g and f and not f.get("abstain")]
    un = [(g, f) for g, f in items if not g and f]
    print(f"\n{name}: {len(items)} câu, {len(ans)} câu có đáp án được trả lời, {len(un)} câu ngoài kho có kết quả, {len(items) - len(ans) - len(un)} không có kết quả hoặc từ chối nhầm")
    for lvl, tag in ((1, "văn bản"), (2, "văn bản + Điều")):
        v = [prf(g, f["cited_refs"], lvl) for g, f in ans]
        m = [sum(x[i] for x in v) / len(v) for i in range(3)]
        print(f"  {tag:16s} Precision {m[0]:.3f}  Recall {m[1]:.3f}  F1 {m[2]:.3f}  (n={len(v)})")
    if un:
        tp = sum(1 for g, f in un if f.get("abstain"))
        fp = sum(1 for g, f in items if g and f and f.get("abstain"))
        print(f"  từ chối: đúng {tp}/{len(un)} câu ngoài kho; từ chối nhầm {fp} câu có đáp án => Precision {tp/(tp+fp) if tp+fp else 0:.3f}  Recall {tp/len(un):.3f}")

report("Bộ dev 40", dev); report("Bộ 25", b25)

# ---- Gộp hai bộ (65 câu) ----
def pooled(items, count_missing_as_zero):
    out = {}
    for lvl, tag in ((1, "văn bản"), (2, "văn bản + Điều")):
        v = [prf(g, f["cited_refs"], lvl) for g, f in items if g and f and not f.get("abstain")]
        if count_missing_as_zero: v += [(0.0, 0.0, 0.0) for g, f in items if g and not f]
        P = sum(x[0] for x in v) / len(v); R = sum(x[1] for x in v) / len(v)
        out[tag] = (P, R, 2 * P * R / (P + R) if P + R else 0.0, len(v))
    return out
both = dev + b25
print("\nGỘP 65 câu (macro: trung bình theo câu)")
for label, z in (("chỉ câu được trả lời", False), ("tính cả câu không có kết quả là 0", True)):
    for tag, (P, R, F, n) in pooled(both, z).items(): print(f"  {label:28s} {tag:16s} Precision {P:.3f}  Recall {R:.3f}  F1 {F:.3f}  (n={n})")
