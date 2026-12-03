"""Round 2 runner (B). One pipeline for every combination: retrieval {base, A2} x answer policy {strict, P} x rescue {off, R}.
  base/A2 : M2-A-final / A's cfg_A2_lean15.json (acore.py = A's code, copied)
  P       : C's --policy partial: abstain only when no claim verifies (insufficient + verified quote -> answer kept)
  R       : if pass 1 says insufficient OR has no verified quote: pass 2 = pass-1 retrieval with TOP1 20 / TOPN 5 + expand(sub-questions
            | question) <= 9000 chars, prompt capped at CAP tokens (chars/3; 0 = no cap) by dropping the lowest-priority blocks
            (K20-only Điều deepest first, then expansions). Final = pass 2 under the policy; if pass 2 abstains, pass 1 under the policy.
  refs    : C's refs=expand: a 'toàn văn' block is reported as its Điều (dense rank order) -- reporting only.
Phases: contexts serial (H.CFG is global) -> LLM in <=3 threads. Usage:
  r2.py <subset> <tag> --ret base|A2 --policy strict|P [--rescue] [--cap 16000] [--s1] [--no-llm]"""
import os, sys, json, time, argparse
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, acore as AC, run as R
H = C.H
ap = argparse.ArgumentParser(); ap.add_argument("sub"); ap.add_argument("tag"); ap.add_argument("--ret", default="base")
ap.add_argument("--policy", default="strict"); ap.add_argument("--rescue", action="store_true"); ap.add_argument("--cap", type=int, default=0)
ap.add_argument("--p2", default="new", help="old = round-1 R pass-2 context (K20 blocks + expansion, no cap), reuses its LLM cache")
ap.add_argument("--s1", action="store_true"); ap.add_argument("--no-llm", action="store_true"); ap.add_argument("--ids", default="")
A = ap.parse_args()
CFG = AC.A2 if A.ret == "A2" else {}; NONCE = int(A.s1); THREADS = int(os.environ.get("B_THREADS", 3))
W = C.world()

def expand_refs(W, blocks, units):
    out = []
    for r, _ in blocks:
        if r.get("path") == "toàn văn":
            k = H.E.norm_num(r["doc_number"]); us = [H.GP.unit_ref(W, u) for u in units if u[0] == k]
            out += [dict(u, path="toàn văn") for u in us if u.get("article")] or [r]
        else: out.append(r)
    return [dict(t) for t in {json.dumps(x, sort_keys=True, ensure_ascii=False): x for x in out}.values()]

bkey = lambda r: (H.E.norm_num(r["doc_number"]), r.get("article", ""), r.get("path", ""))

def pass2(x, qv, base_blocks, cap):
    """-> (blocks, units). Priority: pass-1 blocks, then sub-question expansion, then K20-only blocks (rank order)."""
    q = x["question"]
    C.set_cfg(dict(CFG, TOP1=20, TOPN=5), NONCE); c = AC.ctx(W, q, qv); C.set_cfg(CFG, NONCE)
    if A.p2 == "old":  # round-1 cand.pass2_ctx("R")
        b = list(c["blocks"]); R.expand(W, q, list(c["sel"]), b, H.subquestions(q) or [q], 9000); return b, c["units"]
    have = {bkey(r) for r, _ in base_blocks}
    extra = [(r, t) for r, t in c["blocks"] if bkey(r) not in have]
    b = list(base_blocks); n1 = len(b)
    R.expand(W, q, list(c["sel"]), b, H.subquestions(q) or [q], 9000)
    exp = b[n1:]; have |= {bkey(r) for r, _ in exp}
    blocks = list(base_blocks) + exp + [e for e in extra if bkey(e[0]) not in have]
    if cap:
        while len(blocks) > n1 and len(H.gen_prompt(q, blocks)) / 3 > cap: blocks.pop()
    return blocks, c["units"]

def call(q, blocks):
    p, txt, sec, js = R.gen(q, blocks); cites, bad = H.verify(js, blocks, W)
    return {"p": p, "txt": txt, "sec": sec, "js": js, "cites": cites, "bad": bad}

def final(g, policy):
    """-> (answer?, abstain) for one generation under the policy"""
    ins = bool(g["js"].get("insufficient"))
    if not g["cites"]: return False
    return not ins or policy == "P" or (policy == "P2" and len(g["cites"]) >= 2)  # P2 (C round 2): keep insufficient only with >=2 verified cites

if __name__ == "__main__":
    qs = H.load_set(A.sub)
    if A.ids: qs = [x for x in qs if x["id"] in A.ids.split(",")]
    Q = C.qembed_bge([x["question"] for x in qs]); C.set_cfg(CFG, NONCE)
    P1 = {}
    for x in qs:  # phase 1: contexts (serial)
        c = AC.ctx(W, x["question"], Q[x["question"]])
        P1[x["id"]] = {"c": c, "blocks": list(c["blocks"]), "gate": H.GP.gate(W, x["question"], c["sel"], c["s1"])}
    recs = {}
    for x in qs:
        d = P1[x["id"]]
        recs[x["id"]] = {"id": x["id"], "method": f"{A.ret}+{A.policy}" + ("+R" if A.rescue else ""), "calls": [], "answer": "", "cited_refs": [],
                         "abstain": bool(d["gate"]), "abstain_reason": d["gate"], "s1": round(d["c"]["s1"], 4), "pass2": False,
                         "retrieved_refs": expand_refs(W, d["blocks"], d["c"]["units"]), "in_tok1": round(len(H.gen_prompt(x["question"], d["blocks"])) / 3)}
    todo = [x for x in qs if not P1[x["id"]]["gate"]]
    if A.no_llm:
        out = os.path.join(C.RUNS, f"{A.tag}_{A.sub}.ctx.json")
        json.dump({i: {"in_tok1": r["in_tok1"], "suff": C.suff(x, P1[i]["blocks"])} for x in qs for i, r in [(x["id"], recs[x["id"]])]}, open(out, "w"), indent=0)
        print(out); sys.exit()
    t0 = time.time()
    with ThreadPoolExecutor(THREADS) as ex: G1 = dict(zip([x["id"] for x in todo], ex.map(lambda x: call(x["question"], P1[x["id"]]["blocks"]), todo)))
    trig = [x for x in todo if A.rescue and (G1[x["id"]]["js"].get("insufficient") or not G1[x["id"]]["cites"])]
    P2 = {x["id"]: pass2(x, Q[x["question"]], P1[x["id"]]["blocks"], A.cap) for x in trig}  # serial
    C.set_cfg(CFG, NONCE)
    trig = [x for x in trig if len(P2[x["id"]][0]) > len(P1[x["id"]]["blocks"])]
    with ThreadPoolExecutor(THREADS) as ex: G2 = dict(zip([x["id"] for x in trig], ex.map(lambda x: call(x["question"], P2[x["id"]][0]), trig)))
    for x in todo:
        i = x["id"]; r = recs[i]; g1 = G1[i]
        r["calls"].append({"kind": "gen", "in_chars": len(g1["p"]), "out_chars": len(g1["txt"]), "luna_s": round(g1["sec"], 1)})
        use, blocks, units = g1, P1[i]["blocks"], P1[i]["c"]["units"]
        if i in G2:
            g2 = G2[i]; r["calls"].append({"kind": "gen2", "in_chars": len(g2["p"]), "out_chars": len(g2["txt"]), "luna_s": round(g2["sec"], 1)})
            r["pass2"] = True; r["pass1_answer"] = g1["js"].get("answer", "")
            if final(g2, A.policy) or not final(g1, A.policy): use, (blocks, units) = g2, P2[i]
        ok = final(use, A.policy)
        r.update({"answer": use["js"].get("answer", ""), "cited_refs": use["cites"] if ok else [], "bad_claims": use["bad"],
                  "insufficient": bool(use["js"].get("insufficient")), "abstain": not ok, "abstain_reason": "" if ok else "llm insufficient / no verified quote",
                  "retrieved_refs": expand_refs(W, blocks, units), "ctx_suff": C.suff(x, blocks)})
    out = os.path.join(C.RUNS, f"{A.tag}_{A.sub}.jsonl")
    with open(out, "w", encoding="utf-8") as f:
        for x in qs: f.write(json.dumps(recs[x["id"]], ensure_ascii=False) + "\n")
    print(json.dumps({"out": out, "n": len(qs), "pass2": len(G2), "abstain": sum(r["abstain"] for r in recs.values()), "min": round((time.time() - t0) / 60, 1)}))
