"""0-LLM: for questions where BASE pass 1 abstained (insufficient / no verified quote, not gate) in a base run, does a
rescue context fix sufficiency?  D = base+expand(subq|q), K = K20, KD = K20+expand(subq|q).  Usage: rescue0.py <base_tag>"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, run as R
H = C.H
tag = sys.argv[1]
W = C.world(); gold = {x["id"]: x for x in H.load_set("dev5")}
ab = {}
for sub in C.SUBSETS:
    for n in (0, 1):
        for r in map(json.loads, open(os.path.join(C.RUNS, f"{tag}_s{n}_{sub}.jsonl"), encoding="utf-8")):
            if r["abstain"] and r.get("abstain_reason", "").startswith("llm"): ab.setdefault(r["id"], []).append(n)
Q = C.qembed_bge([gold[i]["question"] for i in ab]); rows = []
for i, ns in ab.items():
    x = gold[i]; q = x["question"]; ans = bool(x["expected_context_refs"]) and bool(C.segs(x))
    C.set_cfg(); c = H.contexts(W, "M2", q, Q[q]); b0 = list(c["blocks"]); sq = H.subquestions(q) or [q]
    b = list(b0); R.expand(W, q, list(c["sel"]), b, sq, 9000)
    C.set_cfg({"TOP1": 20, "TOPN": 5}); c2 = H.contexts(W, "M2", q, Q[q]); k = list(c2["blocks"]); kd = list(k)
    R.expand(W, q, list(c2["sel"]), kd, sq, 9000); C.set_cfg()
    t = lambda bb: round(len(H.gen_prompt(q, bb)) / 3)
    rows.append({"id": i, "cat": x.get("category"), "samples": ns, "answerable": ans, "base": C.suff(x, b0) if ans else None,
                 "D": C.suff(x, b) if ans else None, "K": C.suff(x, k) if ans else None, "KD": C.suff(x, kd) if ans else None,
                 "tok": {"base": t(b0), "D": t(b), "K": t(k), "KD": t(kd)}})
json.dump(rows, open(os.path.join(C.RUNS, f"rescue0_{tag}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
for r in rows: print(json.dumps(r, ensure_ascii=False))
A = [r for r in rows if r["answerable"]]
print(f"llm-abstained: {len(rows)} q ({len(A)} answerable, {len(rows) - len(A)} unanswerable); suff base/D/K/KD:",
      [sum(bool(r[v]) for r in A) for v in ("base", "D", "K", "KD")])
