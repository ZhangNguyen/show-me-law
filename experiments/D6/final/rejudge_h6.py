"""PREREG §4(ii): independent sol re-judgement (nonce 7) of the questions whose answer differs between base and K1 (holdout6, PREREG_holdout6 §5) (per sample),
then recompute dPerf with the new J. Reads run/judge files only; changes no rule."""
import os, sys, json
import numpy as np
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import freeze, final_core as F  # D6 copy of D5 rejudge_h5.py; not in FROZEN (post-hoc audit script)
F.enable_blind()
sys.path.append(r"C:\LegalRAG\experiments\H2"); import judge as JG
G = {x["id"]: x for x in F.H.load_set("holdout6")}
L = lambda f: {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, "runs", f), encoding="utf-8"))}
def rej(items):
    def one(b):
        txt = "\n\n".join(f"### id={i}\nCÂU HỎI: {G[i]['question']}\nĐÁP ÁN CHUẨN: {G[i]['ground_truth']}\nCÂU TRẢ LỜI HỆ THỐNG: {a}" for i, a in b)
        for att in range(2):
            out, _, _ = F.llm.call(JG.PROMPT + "\n" + txt + "\n" * (7 + att), model=JG.JUDGE_MODEL)
            got = {str(s.get("id")): max(0, min(2, int(s.get("score", 0)))) for s in (F.llm.parse_json(out) or {}).get("scores", []) if str(s.get("score", "")).isdigit()}
            if all(i in got for i, _ in b): return got
        return got
    J = {}
    with ThreadPoolExecutor(3) as ex:
        for g in ex.map(one, [items[j:j + 6] for j in range(0, len(items), 6)]): J.update(g)
    return J
ans = [i for i in G if G[i]["expected_context_refs"]]; d_old, d_new = [], []
for s in (0, 1):
    b, k = L(f"base_s{s}_holdout6.jsonl"), L(f"K1_s{s}_holdout6.jsonl")
    jb, jk = json.load(open(os.path.join(HERE, "runs", f"base_s{s}_holdout6.judge_sol.json"))), json.load(open(os.path.join(HERE, "runs", f"K1_s{s}_holdout6.judge_sol.json")))
    ch = [i for i in ans if b[i]["answer"] != k[i]["answer"]]
    ok = lambda r: not r.get("abstain") and r.get("answer")
    Jb = rej([(i, b[i]["answer"]) for i in ch if ok(b[i])]); Jk = rej([(i, k[i]["answer"]) for i in ch if ok(k[i])])
    for i in ch:
        d_old.append(jk.get(i, 0) - jb.get(i, 0)); d_new.append((Jk.get(i, 0) if ok(k[i]) else 0) - (Jb.get(i, 0) if ok(b[i]) else 0))
    print(f"s{s}: changed answerable {len(ch)}")
shift = 1.75 * (sum(d_new) - sum(d_old)) / (2 * len(ans))  # J weight 0.35*10/2 per point, averaged over answerable q and 2 samples
print(json.dumps({"n_changed_pairs": len(d_old), "sumdJ_first": sum(d_old), "sumdJ_rejudge": sum(d_new), "dPerf_shift": round(shift, 3),
                  "note": "dPerf_rejudged = dPerf_first + dPerf_shift (J part only)"}))
