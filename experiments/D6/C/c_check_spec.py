r"""C round 2: empirical check of "S-J60 Perf == K1 by construction": a pass-2 context built from the QUESTION ONLY (before
pass 1 has answered) must give the byte-identical pass-2 prompt that K1 used (dumped in runs/dump_<set>.json), for every
pass-2 question on dev6 and both nonces. 0 LLM. -> prints counts."""
import os, sys, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import final_core as F
F.enable_blind()
H = F.H

def spec_prompt(W, q, qv, nonce):  # mirrors run_set's pass-2 branch, but is called with nothing from pass 1
    F.set_cfg(dict(F.CONFIGS["K1"]["ret"], TOP1=20, TOPN=5), nonce); c = F.ctx(W, q, qv); F.set_cfg(F.CONFIGS["K1"]["ret"], nonce)
    b = list(c["blocks"]); F.expand(W, q, list(c["sel"]), b, H.subquestions(q) or [q])
    return H.gen_prompt(q, b)

W = F.world(); ok = bad = 0; miss = []
for s in ("dev4", "holdout3", "holdout4", "holdout5"):
    d = json.load(open(os.path.join(HERE, "runs", f"dump_{s}.json"), encoding="utf-8"))
    Q = F.qembed_bge([v["question"] for v in d["q"].values()])
    for n in (0, 1):
        for i, v in d["runs"][f"K1_s{n}"].items():
            if not v["rec"]["pass2"]: continue
            q = d["q"][i]["question"]; g2 = v["gens"][-1]
            F.set_cfg(F.CONFIGS["K1"]["ret"], n)
            k1p = H.gen_prompt(q, [tuple(x) for x in g2["blocks"]])  # K1's actual pass-2 prompt (same nonce)
            if spec_prompt(W, q, Q[q], n) == k1p: ok += 1
            else: bad += 1; miss.append((s, n, i))
print(json.dumps({"pass2_runs": ok + bad, "identical": ok, "different": bad, "examples": miss[:10]}))
