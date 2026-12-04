"""M4: chấm phần tất định từ worker/test/m4.json (do worker/measure.mjs ghi): trích đúng văn bản/Điều/Khoản (scripts/eval/score.py).
KHÔNG chấm nội dung câu trả lời (không có judge). Chạy: python experiments/M4/score.py
"""
import io, os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "scripts", "eval"))
from score import score_item

def main(path):
    d = json.load(io.open(path, encoding="utf-8"))
    gold = {}
    for s in {r["set"] for r in d["rows"]}:
        for l in io.open(os.path.join(ROOT, "data", "eval", s + ".jsonl"), encoding="utf-8"):
            if l.strip(): g = json.loads(l); gold[(s, g["id"])] = g["expected_context_refs"]
    keys = ["cite_doc_any", "cite_doc_art_cov", "cite_doc_art_cl_cov"]
    res = {}
    for tag, model in d["models"].items():
        res[tag] = {}
        for r in d["rows"]:
            if r["tag"] != tag or not r.get("final"): continue
            g, cited = gold[(r["set"], r["id"])], r["final"]["cited_refs"]
            res[tag][(r["set"], r["id"])] = score_item(g, cited, [], [1]) if g else {"abstain_no_cite": float(not cited)}
    both = set.intersection(*(set(v) for v in res.values()))
    ans = [k for k in both if gold[k]]; un = [k for k in both if not gold[k]]
    print(f"chỉ tính câu cả hai model đều trả về: {len(ans)} câu có đáp án, {len(un)} câu không trả lời được")
    for tag, model in d["models"].items():
        m = {k: sum(res[tag][i][k] for i in ans) / (len(ans) or 1) for k in keys}
        print(f"{model:36s}", "  ".join(f"{k} {v:.3f}" for k, v in m.items()), f"| từ chối đúng {sum(res[tag][i]['abstain_no_cite'] for i in un):.0f}/{len(un)}")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "worker", "test", "m4.json"))
