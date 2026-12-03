r"""H: LLM judge (gpt-6-luna via codex). 0/1/2 per answerable, non-abstained question; stable batches of 6; cached in llm_cache.
Run: python judge.py runs/r0_M1_dev.jsonl [more.jsonl ...]   -> writes <run>.judge.json {id: score}
"""
import os, sys, json
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import llm, h_core
JUDGE_MODEL = os.environ.get("H_JUDGE", "gpt-6.1-sol")  # debate 3: sol judges luna (no self-grading)

PROMPT = """Bạn là giám khảo chấm câu trả lời hỏi đáp pháp luật Việt Nam. Với MỖI mục, so CÂU TRẢ LỜI HỆ THỐNG với ĐÁP ÁN CHUẨN.
Thang điểm: 2 = đúng và đủ các ý chính của đáp án chuẩn (diễn đạt khác vẫn được); 1 = đúng một phần hoặc thiếu ý quan trọng;
0 = sai, mâu thuẫn đáp án, hoặc không trả lời. Không cộng điểm cho thông tin thừa; trừ điểm nếu thông tin thừa sai.
Không dùng công cụ. Trả về DUY NHẤT JSON: {"scores": [{"id": "...", "score": 0|1|2}]}
"""

def judge_file(path, workers=4):
    setname = os.path.basename(path).rsplit("_", 1)[-1].split(".")[0]  # {tag}_{M}_{set}.jsonl (H2: also holdout2)
    gold = {g["id"]: g for g in h_core.load_set(setname)}
    pred = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    todo = [p for p in pred if gold[p["id"]]["expected_context_refs"] and not p.get("abstain") and p.get("answer")]
    # stable batches: fixed groups of 6 gold ids (file order); a group's prompt only changes if one of its answers changes,
    # so rounds that keep most answers reuse the cached judgements
    order = [g for g in gold if gold[g]["expected_context_refs"]]; T = {p["id"]: p for p in todo}
    batches = [b for b in ([T[i] for i in order[j:j + 6] if i in T] for j in range(0, len(order), 6)) if b]
    def one(b):
        items = "\n\n".join(f"### id={p['id']}\nCÂU HỎI: {gold[p['id']]['question']}\nĐÁP ÁN CHUẨN: {gold[p['id']]['ground_truth']}\n"
                            f"CÂU TRẢ LỜI HỆ THỐNG: {p['answer']}" for p in b)
        for attempt in range(2):
            txt, _, _ = llm.call(PROMPT + "\n" + items + ("\n" * attempt), model=JUDGE_MODEL)
            js = llm.parse_json(txt) or {}
            got = {str(s.get("id")): int(s.get("score", 0)) for s in js.get("scores", []) if str(s.get("score", "")).isdigit() or isinstance(s.get("score"), int)}
            if all(p["id"] in got for p in b): return got
        return got
    out = {p["id"]: 0 for p in pred if gold[p["id"]]["expected_context_refs"]}
    with ThreadPoolExecutor(workers) as ex:
        for got in ex.map(one, batches): out.update({k: max(0, min(2, v)) for k, v in got.items() if k in out})
    missing = [p["id"] for p in todo if p["id"] not in out]
    json.dump(out, open(path.replace(".jsonl", ".judge.json" if JUDGE_MODEL == "gpt-6-luna" else ".judge_sol.json"), "w", encoding="utf-8"), indent=0)
    return out, missing

if __name__ == "__main__":
    for p in sys.argv[1:]:
        o, miss = judge_file(p)
        print(p, "judged", len(o), "mean", round(sum(o.values()) / max(1, len(o)), 3), "missing", miss)
