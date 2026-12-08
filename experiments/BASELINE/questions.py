"""Nạp 65 câu hỏi: dev 40 (rows tag=="luna" trong worker/test/m4.json) + bộ 25 (experiments/B25/out.jsonl), kèm gold và đầu ra hệ thống.
Chạy tự kiểm: python experiments/BASELINE/questions.py"""
import glob, json, os
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def _jl(p):
    with open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def load_gold():
    gold = {}
    for f in glob.glob(str(ROOT / "data" / "eval" / "*.jsonl")):
        s = os.path.basename(f)[:-6]
        for g in _jl(f):
            gold[(s, g["id"])] = g
    return gold


def load_65():
    """Trả list dict: set, id, key, question, ground_truth, gold_refs, system_final, system_in_toks. key = 'set/id' (dev) hoặc id (bộ 25)."""
    gold = load_gold()
    d = json.loads((ROOT / "worker" / "test" / "m4.json").read_text(encoding="utf-8"))
    rp = ROOT / "experiments" / "EVAL" / "retry3_out.jsonl"
    retry = {r["id"]: r.get("final") for r in _jl(rp)} if rp.exists() else {}
    retry_cost = {r["id"]: (r.get("cost") or {}).get("usd") for r in _jl(rp)} if rp.exists() else {}
    items = []
    for r in d["rows"]:
        if r["tag"] != "luna":
            continue
        g = gold[(r["set"], r["id"])]
        toks = [c["in_tok"] for c in (r.get("cost") or {}).get("calls", [])]
        items.append({"set": r["set"], "id": r["id"], "key": f'{r["set"]}/{r["id"]}', "question": g["question"],
                      "ground_truth": g["ground_truth"], "gold_refs": g["expected_context_refs"],
                      "system_final": r.get("final") or retry.get(r["id"]), "system_in_toks": toks,
                      "system_cost": (r.get("cost") or {}).get("usd") if r.get("final") else retry_cost.get(r["id"])})
    for r in _jl(ROOT / "experiments" / "B25" / "out.jsonl"):
        g = gold[("legal_benchmark_25", r["id"])]
        toks = [c["in_tok"] for c in (r.get("cost") or {}).get("calls", [])]
        items.append({"set": "legal_benchmark_25", "id": r["id"], "key": r["id"], "question": g["question"],
                      "ground_truth": g["ground_truth"], "gold_refs": g["expected_context_refs"],
                      "system_final": r.get("final"), "system_in_toks": toks, "system_cost": (r.get("cost") or {}).get("usd")})
    return items


def system_text(it):
    f = it["system_final"] or {}
    if f.get("abstain"):
        return f.get("reason") or f.get("answer") or "(từ chối trả lời)"
    return f.get("answer") or ""


if __name__ == "__main__":
    its = load_65()
    assert len(its) == 65, len(its)
    assert sum(1 for i in its if not i["gold_refs"]) == 4
    assert all(i["system_final"] for i in its), [i["id"] for i in its if not i["system_final"]]
    assert len({(i["set"], i["id"]) for i in its}) == 65
    print("OK: 65 câu, 4 câu ngoài kho (gold rỗng), 61 câu có gold; mọi câu đều có đầu ra hệ thống.")
    from collections import Counter
    print(Counter(i["set"] for i in its))
