r"""Debate 4 shared 0-LLM yardstick (measure step). For each question of a set: does the context handed to the LLM contain
every gold `source_excerpt` segment (flat-normalised; segments split on " | " and on "..."/"…", >= 8 chars)? + prompt tokens.
Compare two measurements with:  protocol.py --ctx-base A.json --ctx-cand B.json

  python ctxsuff.py --set dev4 --cfg "<cfg json>" --out runs\ctx_<name>.json [--code C:\LegalRAG\experiments\H] [--method M2]
--code = directory whose h_core.py builds the contexts (default: this H2 dir), so both sides measure with the SAME function.
Token = prompt chars / 3 (06 rubric convention; Gemma-tokenizer proxy says ~2.84 chars/token, i.e. ~6% more tokens).
Holdout3 is refused (blind until the final round).
"""
import os, sys, json, re, argparse, time

def segments(x):
    out = []
    for part in str(x.get("source_excerpt") or "").split(" | "):
        out += [s.strip(" .;,") for s in re.split(r"\s*(?:\.\.\.|…)\s*", part)]
    return [s for s in out if len(s) >= 8]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--set", required=True); ap.add_argument("--cfg", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--code", default=os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument("--method", default="M2")
    a = ap.parse_args()
    assert "holdout3" not in a.set, "holdout3 stays blind until the final round"
    sys.path.insert(0, os.path.join(a.code, "vendor")); sys.path.insert(0, a.code)
    import h_core as H
    cfg = json.loads(a.cfg); H.CFG.update(cfg); H.GP.P.update({"S1_HARD": H.CFG["S1_HARD"], "S1_LOW": H.CFG["S1_LOW"]})
    qs = H.load_set(a.set); W = H.HWorld(); Q, _ = H.qembed([x["question"] for x in qs]); rows = []
    for x in qs:
        t0 = time.perf_counter(); c = H.contexts(W, a.method, x["question"], Q[x["question"]]); dt = time.perf_counter() - t0
        blocks = c["blocks"]; ctx = H.T.flat("\n".join(t for _, t in blocks))
        segs = [H.T.flat(s) for s in segments(x)]; hit = [s in ctx for s in segs]
        gate = H.GP.gate(W, x["question"], c["sel"], c["s1"])
        rows.append({"id": x["id"], "cat": x.get("category", ""), "answerable": bool(x["expected_context_refs"]),
                     "n_seg": len(segs), "n_hit": sum(hit), "suff": bool(segs) and all(hit),
                     "missing": [s for s, h in zip(segs, hit) if not h],
                     "in_tok": round(len(H.gen_prompt(x["question"], blocks)) / 3), "ctx_tok": round(sum(len(t) for _, t in blocks) / 3),
                     "sel": [W.dk[k]["so_hieu"] for k in c["sel"]], "s1": round(c["s1"], 4), "gate": gate, "ms": round(dt * 1000, 1)})
    json.dump({"set": a.set, "code": a.code, "cfg": cfg, "rows": rows}, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    ans = [r for r in rows if r["answerable"] and r["n_seg"]]
    print(json.dumps({"out": a.out, "suff": f"{sum(r['suff'] for r in ans)}/{len(ans)}",
                      "in_tok_mean": round(sum(r["in_tok"] for r in rows) / len(rows))}, ensure_ascii=False))

if __name__ == "__main__":
    main()
