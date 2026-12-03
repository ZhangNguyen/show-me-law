"""Copy of experiments/H2/judge.py (sol, batches of 6, same prompt) using D5/C llm cache. --nonce N appends N newlines to every batch
prompt => an independent sol re-judgement of the same answers (judge-noise measurement); written to <run>.judge_sol_nN.json."""
import os, sys, json
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import llm, common
JUDGE_MODEL = "gpt-6.1-sol"
PROMPT = """Bạn là giám khảo chấm câu trả lời hỏi đáp pháp luật Việt Nam. Với MỖI mục, so CÂU TRẢ LỜI HỆ THỐNG với ĐÁP ÁN CHUẨN.
Thang điểm: 2 = đúng và đủ các ý chính của đáp án chuẩn (diễn đạt khác vẫn được); 1 = đúng một phần hoặc thiếu ý quan trọng;
0 = sai, mâu thuẫn đáp án, hoặc không trả lời. Không cộng điểm cho thông tin thừa; trừ điểm nếu thông tin thừa sai.
Không dùng công cụ. Trả về DUY NHẤT JSON: {"scores": [{"id": "...", "score": 0|1|2}]}
"""
def judge_file(path, workers=3, nonce=0):
    setname = os.path.basename(path).rsplit("_", 1)[-1].split(".")[0]
    gold = {g["id"]: g for g in common.load_set(setname)}
    pred = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    todo = [p for p in pred if gold[p["id"]]["expected_context_refs"] and not p.get("abstain") and p.get("answer")]
    order = [g for g in gold if gold[g]["expected_context_refs"]]; T = {p["id"]: p for p in todo}
    batches = [b for b in ([T[i] for i in order[j:j + 6] if i in T] for j in range(0, len(order), 6)) if b]
    def one(b):
        items = "\n\n".join(f"### id={p['id']}\nCÂU HỎI: {gold[p['id']]['question']}\nĐÁP ÁN CHUẨN: {gold[p['id']]['ground_truth']}\n"
                            f"CÂU TRẢ LỜI HỆ THỐNG: {p['answer']}" for p in b)
        got = {}
        for attempt in range(2):
            txt, _, _ = llm.call(PROMPT + "\n" + items + ("\n" * (attempt + nonce)), model=JUDGE_MODEL)
            js = llm.parse_json(txt) or {}
            got = {str(s.get("id")): int(s.get("score", 0)) for s in js.get("scores", []) if str(s.get("score", "")).isdigit() or isinstance(s.get("score"), int)}
            if all(p["id"] in got for p in b): return got
        return got
    out = {p["id"]: 0 for p in pred if gold[p["id"]]["expected_context_refs"]}
    with ThreadPoolExecutor(workers) as ex:
        for got in ex.map(one, batches): out.update({k: max(0, min(2, v)) for k, v in got.items() if k in out})
    missing = [p["id"] for p in todo if p["id"] not in out]
    json.dump(out, open(path.replace(".jsonl", ".judge_sol.json" if not nonce else f".judge_sol_n{nonce}.json"), "w", encoding="utf-8"), indent=0)
    return out, missing
if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--nonce=")]
    n = next((int(a.split("=")[1]) for a in sys.argv[1:] if a.startswith("--nonce=")), 0)
    for p in args:
        o, miss = judge_file(p, nonce=n)
        print(os.path.basename(p), "judged", len(o), "mean", round(sum(o.values()) / max(1, len(o)), 3), "missing", miss)
