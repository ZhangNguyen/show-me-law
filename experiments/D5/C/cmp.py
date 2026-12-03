"""Rubric 06 Perf/Cost/Time + paired ΔPerf ± SE using experiments/H2/protocol.py unchanged (imported read-only).
Usage: score.py <set> <base1.jsonl,base2.jsonl> [<cand1.jsonl,...>] [--judge-suffix judge_sol_n1]  (judge file = <run>.<suffix>.json)"""
import os, sys, json, collections, shutil, tempfile
import numpy as np
sys.path.insert(0, r"C:\LegalRAG\experiments\H2"); HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import protocol as PR, common
args = [a for a in sys.argv[1:] if not a.startswith("--")]
suf = next((a.split("=")[1] for a in sys.argv[1:] if a.startswith("--judge-suffix=")), "judge_sol")
SET = args[0]; gold = common.load_set(SET); G = {g["id"]: g for g in gold}
TMP = tempfile.mkdtemp()
def stage(files):  # protocol.config wants <run>.judge_sol.json next to the run: stage copies when another judge file is used
    if suf == "judge_sol": return files
    out = []
    for f in files:
        d = os.path.join(TMP, os.path.basename(f)); shutil.copy(f, d); shutil.copy(f.replace(".jsonl", f".{suf}.json"), d.replace(".jsonl", ".judge_sol.json")); out.append(d)
    return out
def bycat(files):
    agg = collections.defaultdict(list)
    for f in files:
        J = json.load(open(f.replace(".jsonl", f".{suf}.json")))
        for i, v in J.items(): agg[G[i].get("category", "?")].append(v / 2)
    return {c: round(float(np.mean(v)), 3) for c, v in sorted(agg.items())}
B = args[1].split(","); cb = PR.config(gold, stage(B)); print(PR.summary("base", cb)); print("J by cat base", bycat(B))
if len(args) > 2:
    C = args[2].split(","); cc = PR.config(gold, stage(C)); print(PR.summary("cand", cc)); print("J by cat cand", bycat(C))
    print(json.dumps(PR.paired(cb, cc), ensure_ascii=False))
    for cat in sorted({g.get("category", "?") for g in gold}):  # paired ΔPerf per category (answerable part only)
        ids = [g["id"] for g in gold if g.get("category") == cat and cb["mean_q"][g["id"]][0] == "a"]
        if len(ids) < 2: continue
        d = np.array([cc["mean_q"][i][1] - cb["mean_q"][i][1] for i in ids])
        print(f"  {cat:20s} n={len(ids):3d} dPerf_q {d.mean():+.2f} ± {d.std(ddof=1)/np.sqrt(len(d)):.2f}  (per-question Perf scale)")
