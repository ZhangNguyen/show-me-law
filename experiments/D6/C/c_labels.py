r"""C round 1 (0-LLM): (1) reproduce K1 vs base Perf from the D5/final run + judge files with H2/protocol.py;
(2) per (question, sample) labels for K1: J, abstain, pass2, answerable, cites -> runs/labels.json; (3) headroom table."""
import os, sys, json
import numpy as np
sys.path.insert(0, r"C:\LegalRAG\experiments\H2"); sys.path.insert(0, r"C:\LegalRAG\scripts\eval")
import protocol as PR
D5 = r"C:\LegalRAG\experiments\D5\final\runs"; EV = r"C:\LegalRAG\data\eval"; HERE = os.path.dirname(os.path.abspath(__file__))
SETS = {"dev4": ["legal_benchmark_v2.jsonl", "legal_benchmark_complex.jsonl", "holdout_blind.jsonl", "holdout2_blind.jsonl"],
        "holdout3": ["holdout3_blind.jsonl"], "holdout4": ["holdout4_blind.jsonl"], "holdout5": ["holdout5_blind.jsonl"]}
gold = lambda s: [json.loads(l) for f in SETS[s] for l in open(os.path.join(EV, f), encoding="utf-8") if l.strip()]
files = lambda c, s: [os.path.join(D5, f"{c}_s{n}_{s}.jsonl") for n in (0, 1)]

def repro():
    out = {}
    for s in ("holdout5", "dev5"):
        if s == "dev5": g = gold("dev4") + gold("holdout3") + gold("holdout4"); fb, fc = files("base", "dev5"), files("K1", "dev5")
        else: g = gold(s); fb, fc = files("base", s), files("K1", s)
        b, c = PR.config(g, fb), PR.config(g, fc); p = PR.paired(b, c)
        out[s] = {"Perf_base": round(float(np.mean(b["perf_s"])), 3), "Perf_K1": round(float(np.mean(c["perf_s"])), 3), "dPerf": p["dPerf"], "se": p["se_Perf"]}
    return out

def labels():
    L = []
    for s in SETS:
        G = {x["id"]: x for x in gold(s)}
        for n in (0, 1):
            f = files("K1", s)[n]; J = json.load(open(f.replace(".jsonl", ".judge_sol.json")))
            Jb = json.load(open(files("base", s)[n].replace(".jsonl", ".judge_sol.json")))
            for r in map(json.loads, open(f, encoding="utf-8")):
                g = G[r["id"]]
                L.append({"set": s, "n": n, "id": r["id"], "cat": g.get("category", ""), "ans": bool(g["expected_context_refs"]),
                          "J": J.get(r["id"], 0), "Jbase": Jb.get(r["id"], 0), "abstain": r["abstain"], "pass2": r["pass2"],
                          "gate": bool(r.get("abstain_reason", "").startswith(("s1<", "province", "anchor"))) and not r["calls"],
                          "insufficient": r.get("insufficient", False), "ncite": len(r["cited_refs"])})
    return L

if __name__ == "__main__":
    R = repro(); print(json.dumps(R)); L = labels()
    json.dump(L, open(os.path.join(HERE, "runs", "labels.json"), "w", encoding="utf-8"), ensure_ascii=False)
    for grp, sel in (("dev4+h3", ("dev4", "holdout3")), ("h4+h5", ("holdout4", "holdout5")), ("dev6", tuple(SETS))):
        x = [l for l in L if l["set"] in sel]; a = [l for l in x if l["ans"]]; u = [l for l in x if not l["ans"]]
        print(grp, {"runs": len(x), "ans": len(a), "unans": len(u),
                    "ans_abstain": sum(l["abstain"] for l in a), "ans_gate_abstain": sum(l["gate"] for l in a),
                    "ans_answered_J0": sum(not l["abstain"] and l["J"] == 0 for l in a), "ans_answered_J1": sum(not l["abstain"] and l["J"] == 1 for l in a),
                    "ans_answered_J2": sum(not l["abstain"] and l["J"] == 2 for l in a), "ans_J<2_nopass2": sum(not l["abstain"] and l["J"] < 2 and not l["pass2"] for l in a),
                    "unans_answered": sum(not l["abstain"] for l in u), "unans_gate": sum(l["gate"] for l in u), "pass2": sum(l["pass2"] for l in x)})
