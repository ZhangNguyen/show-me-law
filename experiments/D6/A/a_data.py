r"""D6/A: 0-LLM dataset for the Jev gate on dev6 (dev4+holdout3+holdout4+holdout5).
Per question: pass-1 blocks (as K1 builds them), pass-1/pass-2 prompt sizes (pass-2 context built exactly as final_core.run_set),
and labels from the reproduced K1/base runs (runs/*.jsonl + judge). -> data_dev6.json"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import final_core as F
H, GP = F.H, F.GP
SUBS = ["dev4", "holdout3", "holdout4", "holdout5"]

def runs(cfg, sub):
    out = []
    for n in (0, 1):
        p = os.path.join(HERE, "runs", f"{cfg}_s{n}_{sub}.jsonl")
        R = {r["id"]: r for r in map(json.loads, open(p, encoding="utf-8"))}
        J = json.load(open(p.replace(".jsonl", ".judge_sol.json")))
        out.append((R, J))
    return out

W = F.world(); rows = []
for sub in SUBS:
    qs = H.load_set(sub); Q = F.qembed_bge([x["question"] for x in qs]); K = runs("K1", sub); B = runs("base", sub)
    for x in qs:
        q = x["question"]; F.set_cfg({}, 0)
        c = F.ctx(W, q, Q[q]); b1 = list(c["blocks"]); gate = GP.gate(W, q, c["sel"], c["s1"])
        F.set_cfg(dict(TOP1=20, TOPN=5), 0); c2 = F.ctx(W, q, Q[q]); F.set_cfg({}, 0)
        b2 = list(c2["blocks"]); F.expand(W, q, list(c2["sel"]), b2, H.subquestions(q) or [q])
        k = [R[x["id"]] for R, _ in K]
        rows.append({"id": x["id"], "set": sub, "cat": x.get("category", ""), "q": q, "answerable": bool(x["expected_context_refs"]),
                     "exp": x["expected_context_refs"], "gate": gate, "s1": c["s1"], "nsub": len(H.subquestions(q)),
                     "p1_chars": len(H.gen_prompt(q, b1)), "p2_chars": len(H.gen_prompt(q, b2)), "p2_same": H.gen_prompt(q, b2) == H.gen_prompt(q, b1),
                     "blocks": [[r["doc_number"], r.get("article", ""), r.get("path", ""), t] for r, t in b1],
                     "trig": [bool(r["pass2"]) for r in k], "K1_abst": [r["abstain"] for r in k],
                     "K1_calls": [r["calls"] for r in k], "K1_J": [J.get(x["id"]) for _, J in K],
                     "base_J": [J.get(x["id"]) for _, J in B], "base_abst": [R[x["id"]]["abstain"] for R, _ in B]})
json.dump(rows, open(os.path.join(HERE, "data_dev6.json"), "w", encoding="utf-8"), ensure_ascii=False)
print(len(rows), sum(any(r["trig"]) for r in rows), sum(bool(r["gate"]) for r in rows))
