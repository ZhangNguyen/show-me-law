"""B candidates as post-processing of the BASE records (non-triggered questions keep the base record byte-for-byte, so the
paired difference comes only from triggered questions; the base gen cache was lost in the 13:50 crash, see B_round1.md).
  R  : rescue. Trigger = base pass 1 abstained by the LLM (insufficient / no verified quote; not gate). Pass 2 context =
       K20 context (TOP1 20, TOPN 5) + expand(sub-questions | question) <= 9000 chars. +1 gen call on triggered only.
  P  : planner (plan.py, runs in parallel with gen 1 in prod). Trigger = planner returned queries. Pass 2 context = base +
       expand(planner queries) <= 9000 chars. Gen 1 is cancelled (cost counted in full, latency not).
  PR : P, else R.
Calls carry "par": True when they overlap another call (cost counted, latency = max, see bscore.constraints).
Usage: cand.py <mode> <base_tag> <out_tag>   (both samples, all subsets; 3 codex threads)"""
import os, sys, json, copy
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, run as R
H = C.H
mode, btag, otag = sys.argv[1], sys.argv[2], sys.argv[3]
W = C.world(); gold = {x["id"]: x for x in H.load_set("dev5")}
plan = {r["id"]: r for r in json.load(open(os.path.join(C.RUNS, "plan_dev5.json"), encoding="utf-8"))} if "P" in mode else {}
Q = C.qembed_bge([x["question"] for x in gold.values()])

def pass2_ctx(x, kind):
    q = x["question"]
    if kind == "R":
        C.set_cfg({"TOP1": 20, "TOPN": 5}); c = H.contexts(W, "M2", q, Q[q]); b = list(c["blocks"]); C.set_cfg()
        R.expand(W, q, list(c["sel"]), b, H.subquestions(q) or [q], 9000)
    else:
        C.set_cfg(); c = H.contexts(W, "M2", q, Q[q]); b = list(c["blocks"])
        R.expand(W, q, list(c["sel"]), b, plan[x["id"]]["q"], 9000)
    return b

def prepare(rec, n):
    """single-threaded (H.CFG is global): -> (out record, blocks or None)"""
    x = gold[rec["id"]]; out = copy.deepcopy(rec); out["method"] = mode
    if rec.get("error") or (rec["abstain"] and not rec.get("abstain_reason", "").startswith("llm")): return out, None  # gate abstain
    pl = plan.get(rec["id"], {})
    kind = "P" if pl.get("q") else "R" if "R" in mode and rec["abstain"] else None
    if pl.get("call"): out["calls"] = [dict(pl["call"], kind="plan", par=not kind or kind == "R")] + out["calls"]
    if not kind: return out, None
    if kind == "P": out["calls"] = [dict(c, par=True) if c["kind"] == "gen" else c for c in out["calls"]]  # gen 1 cancelled
    blocks = pass2_ctx(x, kind); C.set_cfg(nonce=n); out["pass2"] = kind
    return out, blocks

def finish(args):
    out, blocks = args
    if blocks is None: return out
    p, txt, sec, js = R.gen(gold[out["id"]]["question"], blocks)
    out["calls"].append({"kind": "gen2", "in_chars": len(p), "out_chars": len(txt), "luna_s": round(sec, 1)})
    cites, bad = H.verify(js, blocks, W)
    out.update({"pass1_answer": out.get("answer", ""), "answer": js.get("answer", ""), "cited_refs": cites, "bad_claims": bad,
                "insufficient": bool(js.get("insufficient")), "retrieved_refs": [r for r, _ in blocks], "abstain": False, "abstain_reason": "",
                "ctx_text": H.T.flat("\n".join(t for _, t in blocks))})
    if js.get("insufficient") or not cites:
        out.update({"abstain": True, "abstain_reason": "llm insufficient / no verified quote", "cited_refs": []})
    return out

if __name__ == "__main__":
    for n in (0, 1):
        C.set_cfg(nonce=n)
        for sub in C.SUBSETS:
            recs = [json.loads(l) for l in open(os.path.join(C.RUNS, f"{btag}_s{n}_{sub}.jsonl"), encoding="utf-8")]
            prep = [prepare(r, n) for r in recs]; C.set_cfg(nonce=n)  # CFG frozen during the threaded gen phase
            with ThreadPoolExecutor(int(os.environ.get("B_THREADS", 3))) as ex: res = list(ex.map(finish, prep))
            with open(os.path.join(C.RUNS, f"{otag}_s{n}_{sub}.jsonl"), "w", encoding="utf-8") as f:
                for r in res: f.write(json.dumps(r, ensure_ascii=False) + "\n")
            print(json.dumps({"s": n, "sub": sub, "n": len(res), "pass2": {k: sum(r.get("pass2") == k for r in res) for k in "PR"},
                              "abstain": sum(r["abstain"] for r in res)}), flush=True)
