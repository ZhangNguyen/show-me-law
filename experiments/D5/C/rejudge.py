"""Judge-noise audit: independent sol re-judgement (nonce) of the CHANGED questions of A2 (A's rows) and R (B's runs); recompute Δ
with the new J. Output runs/rejudge_<name>.json. Usage: rejudge.py A2 | R"""
import os, sys, json, math
import numpy as np
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import llm, common, judge as JG
NONCE = 7
def rejudge(G, items):  # items: [(id, answer)] judged in file order, batches of 6 (like A's judge())
    batches = [items[j:j + 6] for j in range(0, len(items), 6)]
    def one(b):
        txt = "\n\n".join(f"### id={i}\nCÂU HỎI: {G[i]['question']}\nĐÁP ÁN CHUẨN: {G[i]['ground_truth']}\nCÂU TRẢ LỜI HỆ THỐNG: {a}" for i, a in b)
        for att in range(2):
            out, _, _ = llm.call(JG.PROMPT + "\n" + txt + "\n" * (NONCE + att), model=JG.JUDGE_MODEL)
            js = llm.parse_json(out) or {}
            got = {str(s.get("id")): max(0, min(2, int(s.get("score", 0)))) for s in js.get("scores", []) if str(s.get("score", "")).isdigit()}
            if all(i in got for i, _ in b): return got
        return got
    J = {}
    with ThreadPoolExecutor(3) as ex:
        for g in ex.map(one, batches): J.update(g)
    return J
if sys.argv[1] == "A2":
    G = {x["id"]: x for x in common.load_set("holdout3") + common.load_set("holdout4")}
    rows = json.load(open(r"C:\LegalRAG\experiments\D5\A\runs\A2s0_h34.json", encoding="utf-8"))["per_sample"][0]["rows"]
    ok = lambda r, s: G[r["id"]]["expected_context_refs"] and not r["abs_" + s] and r["ans_" + s]
    Jb = rejudge(G, [(r["id"], r["ans_b"]) for r in rows if ok(r, "b")]); Jc = rejudge(G, [(r["id"], r["ans_c"]) for r in rows if ok(r, "c")])
    na = sum(bool(x["expected_context_refs"]) for x in G.values())
    d_old = [r["cand"] - r["base"] for r in rows if r["kind"] == "a"]
    d_new = [r["cand"] - r["base"] + 1.75 * ((Jc.get(r["id"], 0) - (r["Jc"] or 0)) - (Jb.get(r["id"], 0) - (r["Jb"] or 0))) for r in rows if r["kind"] == "a"]
    flips = sum((Jb.get(r["id"], 0) != (r["Jb"] or 0)) for r in rows if ok(r, "b")) + sum((Jc.get(r["id"], 0) != (r["Jc"] or 0)) for r in rows if ok(r, "c"))
    pad = lambda d: np.array(d + [0.0] * (na - len(d)))
    res = {"judged": len(Jb) + len(Jc), "J_flips": flips, "dPerf_ans_old": round(float(pad(d_old).mean()), 3), "dPerf_ans_rejudged": round(float(pad(d_new).mean()), 3),
           "se_rejudged": round(float(pad(d_new).std(ddof=1) / math.sqrt(na)), 3), "dPerf_ans_avg2judges": round(float((pad(d_old) + pad(d_new)).mean() / 2), 3)}
else:
    G = {x["id"]: x for x in common.load_set("dev5")}; res = {"per_sample": []}
    for n in (0, 1):
        base = common.load_run(rf"C:\LegalRAG\experiments\D5\B\runs\base_s{n}_dev5.jsonl"); R = common.load_run(rf"C:\LegalRAG\experiments\D5\B\runs\R_s{n}_dev5.jsonl")
        Jb0 = json.load(open(rf"C:\LegalRAG\experiments\D5\B\runs\base_s{n}_dev5.judge_sol.json")); Jr0 = json.load(open(rf"C:\LegalRAG\experiments\D5\B\runs\R_s{n}_dev5.judge_sol.json"))
        ch = [i for i in G if G[i]["expected_context_refs"] and R[i].get("pass2")]
        ok = lambda P, i: not P[i].get("abstain") and P[i].get("answer")
        Jb = rejudge(G, [(i, base[i]["answer"]) for i in ch if ok(base, i)]); Jr = rejudge(G, [(i, R[i]["answer"]) for i in ch if ok(R, i)])
        na = sum(bool(x["expected_context_refs"]) for x in G.values())
        old = sum(1.75 * (Jr0.get(i, 0) - Jb0.get(i, 0)) for i in ch) / na; new = sum(1.75 * (Jr.get(i, 0) - Jb.get(i, 0)) for i in ch) / na
        res["per_sample"].append({"sample": n, "triggered_answerable": len(ch), "J_part_dPerf_old": round(old, 3), "J_part_dPerf_rejudged": round(new, 3),
                                  "J_flips": sum(Jr.get(i, 0) != Jr0.get(i, 0) for i in ch if ok(R, i)) + sum(Jb.get(i, 0) != Jb0.get(i, 0) for i in ch if ok(base, i))})
json.dump(res, open(os.path.join(HERE, "runs", f"rejudge_{sys.argv[1]}.json"), "w"), indent=1); print(json.dumps(res))
