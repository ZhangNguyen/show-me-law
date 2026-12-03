r"""C round 1: rebuild K1 / base on dev6 subsets from the LLM cache only (0 codex calls), check every record equals the
D5/final run file, and dump what Jev needs: pass-1/pass-2 blocks per question + every generation's JSON (claims, quotes).
  python c_dump.py            -> runs/dump_<set>.json + runs/repro.json
Uses the D6/C copy of final_core.py / llm.py (cache = D6/C/llm_cache.json, a copy of D5's): never writes D5."""
import os, sys, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import final_core as F
llm = F.llm; assert llm.CACHE_P.startswith(HERE)
D5 = r"C:\LegalRAG\experiments\D5\final\runs"
F.enable_blind()  # holdout5 is part of dev6 now (seen); holdout6 is never registered here

def cache_only(prompt, effort="low", model="gpt-6-luna", **kw):
    tag = "" if model == "gpt-6-luna" else model + "|"
    k = hashlib.sha1((tag + effort + "\n" + prompt).encode("utf-8")).hexdigest()
    if k not in llm._cache: raise RuntimeError("cache miss")
    return llm._cache[k]["text"], llm._cache[k]["sec"], True
llm.call = cache_only

GENS = {}  # prompt sha1 -> generation summary
_gen = F.gen
def gen(q, blocks, W):
    g = _gen(q, blocks, W)
    GENS[hashlib.sha1(g["p"].encode()).hexdigest()] = {"q": q, "js": g["js"], "cites": g["cites"], "bad": g["bad"],
                                                        "blocks": [[r, t] for r, t in blocks]}
    return g
F.gen = gen
sig = lambda r: json.dumps([r.get("answer"), r.get("cited_refs"), r.get("abstain"), r.get("retrieved_refs"), r.get("pass2")], sort_keys=True, ensure_ascii=False)

def main():
    W = F.world(); repro = {}
    for s in ("dev4", "holdout3", "holdout4", "holdout5"):
        qs = F.H.load_set(s); dump = {"set": s, "q": {x["id"]: {k: x[k] for k in ("question", "category", "expected_context_refs")} for x in qs}, "runs": {}}
        for cfg in ("base", "K1"):
            for n in (0, 1):
                GENS.clear(); res = F.run_set(W, qs, cfg, n, threads=1)
                old = {r["id"]: r for r in map(json.loads, open(os.path.join(D5, f"{cfg}_s{n}_{s}.jsonl"), encoding="utf-8"))}
                same = sum(sig(r) == sig(old[r["id"]]) for r in res)
                repro[f"{cfg}_s{n}_{s}"] = [same, len(res)]; print(cfg, n, s, same, "/", len(res), flush=True)
                if cfg == "K1":  # per question: pass-1 / pass-2 generation (K1 pass 1 == base generation, same prompt)
                    by_q = {}
                    for g in GENS.values(): by_q.setdefault(g["q"], []).append(g)
                    out = {}
                    for x, r in zip(qs, res):
                        gs = by_q.get(x["question"], [])
                        out[x["id"]] = {"rec": r, "gens": gs}
                    dump["runs"][f"K1_s{n}"] = out
        json.dump(dump, open(os.path.join(HERE, "runs", f"dump_{s}.json"), "w", encoding="utf-8"), ensure_ascii=False)
    json.dump(repro, open(os.path.join(HERE, "runs", "repro.json"), "w"), indent=0)

if __name__ == "__main__":
    main()
