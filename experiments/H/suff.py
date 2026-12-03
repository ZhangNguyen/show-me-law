r"""Round 3 / R3: context sufficiency (0 LLM) = share of answerable questions whose context holds EVERY gold source_excerpt
segment (flat-normalised), overall and per category. Same measure as d3_budget.py. Prints aggregates only.
Run: python suff.py --set holdout2 --cfg '<cfg json>'
"""
import os, sys, json, argparse
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h_core as H

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--set", required=True); ap.add_argument("--cfg", required=True)
    a = ap.parse_args(); H.CFG.update(json.loads(a.cfg)); H.GP.P.update({"S1_HARD": H.CFG["S1_HARD"], "S1_LOW": H.CFG["S1_LOW"]})
    qs = H.load_set(a.set); W = H.HWorld(); Q, _ = H.qembed([x["question"] for x in qs])
    ok, n, tok = defaultdict(int), defaultdict(int), []
    for x in qs:
        c = H.contexts(W, "M2", x["question"], Q[x["question"]]); ctx = H.T.flat("\n".join(t for _, t in c["blocks"]))
        tok.append(len(ctx) / 3)
        if not x["expected_context_refs"]: continue
        segs = [H.T.flat(s) for s in (x.get("source_excerpt") or "").split(" | ") if s.strip()]
        hit = bool(segs) and all(s in ctx for s in segs)
        for k in ("ALL", x.get("category", "")): ok[k] += hit; n[k] += 1
    print(json.dumps({"suff": {k: f"{ok[k]}/{n[k]}" for k in n}, "ctx_tok_mean": int(sum(tok) / len(tok))}, ensure_ascii=False))

if __name__ == "__main__":
    main()
