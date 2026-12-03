"""C round 3: does experiments/D5/final (B's frozen runner) reproduce round-2 numbers on dev5 from cache?
(a) record-level identity of final runs vs B's round-2 runs (base <-> B0, K1 <-> P2RX), per subset and sample;
(b) Perf / ΔPerf ± SE via H2/protocol.py on dev5, using the round-2 judge files (valid only when (a) is 100%)."""
import os, sys, json, shutil, tempfile
sys.path.insert(0, r"C:\LegalRAG\experiments\H2"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import protocol as PR, common
FR = os.environ.get("FR", r"C:\LegalRAG\experiments\D5\final\runs"); BR = r"C:\LegalRAG\experiments\D5\B\runs"  # FR: runs to check
KEYS = ("answer", "cited_refs", "abstain", "retrieved_refs", "pass2")
pairs = {"base": "B0", "K1": "P2RX"}; ok_all = True; tmp = tempfile.mkdtemp(); files = {k: [] for k in pairs}
for fin, r2 in pairs.items():
    for n in (0, 1):
        lines = []
        for s in ("dev4", "holdout3", "holdout4"):
            a, b = common.load_run(rf"{FR}\{fin}_s{n}_{s}.jsonl"), common.load_run(rf"{BR}\{r2}_s{n}_{s}.jsonl")
            diff = [i for i in b if any(a[i].get(k, False if k == "pass2" else None) != b[i].get(k, False if k == "pass2" else None) for k in KEYS)]
            ok_all &= not diff and set(a) == set(b)
            print(f"{fin:4s} s{n} {s:8s} identical {len(b) - len(diff)}/{len(b)}" + (f"  DIFF {diff[:6]}" if diff else ""))
            lines += [json.dumps(a[i], ensure_ascii=False) + "\n" for i in a]
        p = os.path.join(tmp, f"{fin}_s{n}_dev5.jsonl"); open(p, "w", encoding="utf-8").writelines(lines)
        shutil.copy(rf"{BR}\{r2}_s{n}_dev5.judge_sol.json", p.replace(".jsonl", ".judge_sol.json")); files[fin].append(p)
gold = common.load_set("dev5"); b, c = PR.config(gold, files["base"]), PR.config(gold, files["K1"]); pp = PR.paired(b, c)
print(PR.summary("base", b)); print(PR.summary("K1", c)); print(json.dumps(pp))
print("REPRODUCED" if ok_all and abs(sum(b["perf_s"]) / 2 - 8.885) < 0.005 and abs(sum(c["perf_s"]) / 2 - 9.170) < 0.005 and abs(pp["dPerf"] - 0.285) < 0.005 else "NOT REPRODUCED")
