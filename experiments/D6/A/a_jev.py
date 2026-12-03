r"""D6/A: Jev gate "is the pass-1 context enough?" on dev6 rows (data_dev6.json). One Jev request per question, several
question variants in the same request (state billed once). Results -> jev_out_<tag>.json {id: {key: p, '_lat': s, '_tok': n}}.
  python a_jev.py <tag> <ids_file|all|calib|test> [--head N] [--dry]"""
import os, sys, json, argparse
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, r"C:\LegalRAG\experiments\D6\common")
from jev import Jev  # noqa: E402
import time
_rep = os.replace
def _replace(a, b):  # shortcut: Windows AV briefly locks the fresh cache file; retry instead of losing a paid Jev answer
    for k in range(10):
        try: return _rep(a, b)
        except PermissionError: time.sleep(0.3 * (k + 1))
    return _rep(a, b)
os.replace = _replace

def state(r, head=160, maxb=12):
    """question + doc/Điều label + first `head` chars of each pass-1 block (compact; never near the 32 KB long-context mode)"""
    lines = [f"CÂU HỎI: {r['q']}", "", "NGỮ CẢNH LƯỢT 1 (chỉ phần đầu mỗi khối):"]
    for i, (doc, art, path, t) in enumerate(r["blocks"][:maxb]):
        lab = " ".join(x for x in (doc, art, path if path and path != art else "") if x)
        lines.append(f"[B{i}] {lab}: " + " ".join(body(t, path)[:head].split()))
    return "\n".join(lines)

import re
NGAY = re.compile(r"ngày\s+\d+\s+tháng\s+\d+\s+năm\s+\d{4}")
def body(t, path):
    """header blocks ('toàn văn' / 'phần đầu'): skip the boilerplate (agency, motto, number, date) -> start at the title"""
    if path in ("toàn văn", "phần đầu"):
        m = NGAY.search(t[:600])
        if m: t = t[m.end():]
        t = t.split("Căn cứ")[0] if "Căn cứ" in t[:400] else t
    return t

QV = {  # variants asked in ONE request
    "suff_vi": {"type": "noul", "instructions": "Các khối ngữ cảnh pháp luật ở trên (mới chỉ thấy phần đầu mỗi khối) có chứa đúng văn bản và Điều cần để trả lời ĐẦY ĐỦ mọi vế của câu hỏi không?"},
    "suff_en": {"type": "noul", "instructions": "A legal QA system retrieved the context blocks listed in the state (only the first characters of each block are shown). Do these blocks come from the right legal documents and articles to fully answer every part of the question?"},
    "miss_en": {"type": "noul", "instructions": "Does answering the question require a legal document or topic that is NOT among the retrieved context blocks (e.g. the question asks about a second law, a different subject, or something the listed documents do not regulate)?"},
    "cov_en": {"type": "score", "instructions": "How well do the retrieved context blocks cover what the question asks?",
               "criteria": ["unrelated: the blocks are about a different subject", "partial: some parts of the question are covered, others are not", "full: the blocks address every part of the question"]},
    "cov2": {"type": "score", "instructions": "How well do the retrieved blocks cover the question?", "criteria": ["different subject", "partly", "every part"]},
}

def run(rows, tag, keys, head, workers=4, maxb=12):
    j = Jev(cache=os.path.join(HERE, "jev_cache.json"), ledger=os.path.join(HERE, "jev_ledger.jsonl"), cap_usd=0.015)
    qs = {k: QV[k] for k in keys}
    def one(r):
        o = j.decide(state(r, head, maxb), qs); a = o["answers"]; out = {"_lat": o.get("_latency_s"), "_tok": o.get("usage", {}).get("input_tokens"), "_cached": o["_cached"]}
        for k in keys:
            x = a.get(k, {})
            out[k] = x.get("noul") if x.get("type") == "noul" else x.get("score") if x.get("type") == "score" else None
        return r["id"], out
    p = os.path.join(HERE, f"jev_out_{tag}.json"); res = json.load(open(p)) if os.path.exists(p) else {}
    with ThreadPoolExecutor(workers) as ex:
        for i, o in ex.map(one, rows): res[i] = o
    json.dump(res, open(p, "w"), indent=0)
    print(tag, len(res), "spent", round(j.spent, 6))
    return res

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("tag"); ap.add_argument("ids"); ap.add_argument("--head", type=int, default=160)
    ap.add_argument("--keys", default=",".join(QV)); ap.add_argument("--dry", action="store_true"); ap.add_argument("--workers", type=int, default=4); ap.add_argument("--maxb", type=int, default=12)
    a = ap.parse_args()
    R = [r for r in json.load(open(os.path.join(HERE, "data_dev6.json"), encoding="utf-8")) if not r["gate"]]
    S = {"calib": ("dev4", "holdout3"), "test": ("holdout4", "holdout5")}
    if a.ids == "all": rows = R
    elif a.ids in S: rows = [r for r in R if r["set"] in S[a.ids]]
    else: ids = json.load(open(a.ids)); rows = [r for r in R if r["id"] in ids]
    if a.dry:
        L = [len(state(r, a.head, a.maxb).encode()) for r in rows]; print(len(rows), "state bytes mean", sum(L) // len(L), "max", max(L)); print(state(rows[0], a.head)); sys.exit()
    run(rows, a.tag, a.keys.split(","), a.head, a.workers, a.maxb)
