r"""C round 2: check the frozen D6/final runner copy (same sha256) against D5/final runs on dev6, 0 LLM / 0 Jev USD.
(1) base/K1 records == D5 runs (dev4+holdout3+holdout4+holdout5), ignoring t_det_ms; (2) S-J60 answer records == K1;
(3) S-J60 Jev scores == experiments/D6/A outputs where cached; (4) write dev6 judge files (D5 sol judge; S-J60 reuses K1's
only if every record is identical) so score_final.py runs with 0 codex calls."""
import os, json
HERE = os.path.dirname(os.path.abspath(__file__)); RUNS = os.path.join(HERE, "runs"); D5 = r"C:\LegalRAG\experiments\D5\final\runs"
SUBS = ("dev4", "holdout3", "holdout4", "holdout5")
KEYS = ("answer", "cited_refs", "abstain", "retrieved_refs", "pass2", "insufficient", "abstain_reason")
sig = lambda r: json.dumps({**{k: r.get(k) for k in KEYS}, "calls": [(c["kind"], c["in_chars"], c["out_chars"]) for c in r.get("calls", [])]},
                           sort_keys=True, ensure_ascii=False)  # 'cached'/'luna_s' differ between a live run and a cache rebuild
load = lambda p: [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
out = {}
for cfg in ("base", "K1"):
    for n in (0, 1):
        new = {r["id"]: r for r in load(os.path.join(RUNS, f"{cfg}_s{n}_dev6.jsonl"))}; J = {}; same = tot = 0
        for s in SUBS:
            for r in load(os.path.join(D5, f"{cfg}_s{n}_{s}.jsonl")): tot += 1; same += sig(r) == sig(new[r["id"]])
            J.update(json.load(open(os.path.join(D5, f"{cfg}_s{n}_{s}.judge_sol.json"))))
        out[f"{cfg}_s{n}"] = [same, tot]
        json.dump(J, open(os.path.join(RUNS, f"{cfg}_s{n}_dev6.judge_sol.json"), "w"), indent=0)
A = {}
for f in ("jev_out_pilot.json", "jev_out_calib.json", "jev_out_calibA.json", "jev_out_test.json"):
    p = os.path.join(r"C:\LegalRAG\experiments\D6\A", f)
    if os.path.exists(p): A.update({k: v for k, v in json.load(open(p)).items() if isinstance(v, dict) and "miss_en" in v})
for n in (0, 1):
    k1 = {r["id"]: r for r in load(os.path.join(RUNS, f"K1_s{n}_dev6.jsonl"))}; S = load(os.path.join(RUNS, f"S-J60_s{n}_dev6.jsonl"))
    same = sum(sig(r) == sig(k1[r["id"]]) for r in S)
    hit = [r for r in S if r.get("jev_miss_en") is not None]
    agree = sum(abs(r["jev_miss_en"] - A[r["id"]]["miss_en"]) < 1e-9 for r in hit if r["id"] in A)
    out[f"S-J60_s{n}"] = {"records_eq_K1": [same, len(S)], "jev_hits": len(hit), "jev_hits_in_A": sum(r["id"] in A for r in hit), "miss_en_equal_A": agree,
                         "jev_err": sum(bool(r.get("jev_error")) for r in S), "spec": sum(bool(r.get("spec")) for r in S)}
    if same == len(S):
        J = json.load(open(os.path.join(RUNS, f"K1_s{n}_dev6.judge_sol.json")))
        json.dump(J, open(os.path.join(RUNS, f"S-J60_s{n}_dev6.judge_sol.json"), "w"), indent=0)
json.dump(out, open(os.path.join(HERE, "verify_d6.json"), "w"), indent=1); print(json.dumps(out))
