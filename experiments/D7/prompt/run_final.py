r"""Debate 6 final runner (D6/final). holdout6 is REFUSED without --final; --final also requires FROZEN_d6.json to match.
Debate 5 final runner: base / K1 / K2 on one set, 2 samples (NONCE 0/1), refs=expand. Writes runs/<cfg>_s<n>_<set>.jsonl.
  python run_final.py <set> <base|K1|K2> [--samples 2] [--threads 3] [--cache-only] [--final]
  set: dev4 | holdout3 | holdout4 | dev5 | holdout5 | dev6 | holdout6 (holdout6 is REFUSED without --final; --final also requires the code/cfg
  hashes to match FROZEN_d6.json). --cache-only: fail instead of calling codex (reproduction checks)."""
import os, sys, json, time, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import freeze  # before final_core: final_core puts experiments/H (which has its own freeze.py) first on sys.path
import final_core as F

def cache_only(llm):
    """llm.call that raises on a cache miss (same key as llm.call: sha1(model tag + effort + prompt))"""
    import hashlib
    real = llm.call
    def call(prompt, effort="low", model="gpt-6-luna", **kw):
        tag = "" if model == "gpt-6-luna" else model + "|"
        if hashlib.sha1((tag + effort + "\n" + prompt).encode("utf-8")).hexdigest() not in llm._cache:
            raise RuntimeError("cache miss in --cache-only mode")
        return real(prompt, effort=effort, model=model, **kw)
    return call

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("set"); ap.add_argument("cfg", choices=list(F.CONFIGS))
    ap.add_argument("--samples", type=int, default=2); ap.add_argument("--threads", type=int, default=3)
    ap.add_argument("--cache-only", action="store_true"); ap.add_argument("--final", action="store_true")
    ap.add_argument("--jev-cache-only", action="store_true"); ap.add_argument("--jev-cache", default=None)  # repro checks: Jev from a seeded cache, 0 USD
    a = ap.parse_args()
    if a.set == "holdout7" and not a.final: sys.exit("REFUSED: holdout7 is blind; run only with --final per PREREG_holdout7.md")
    if a.set in ("holdout6", "holdout7"):
        F.enable_blind()  # D7: holdout6 already scored once (debate 6); exploratory re-use, no freeze check
    GEN = {"K1T": ("gpt-6.1-terra", "medium"), "K1PS": ("gpt-6.2-sol", "low")}
    if a.cfg in GEN: os.environ["GEN_MODEL"], os.environ["GEN_EFFORT"] = GEN[a.cfg]
    assert a.threads <= 3, "BRIEF: <= 3 codex threads"
    if a.jev_cache_only: F.JEV_CACHE_ONLY = True
    if a.jev_cache:
        if a.set == "holdout6": sys.exit("REFUSED: holdout6 uses the frozen Jev cache path")
        F.JEV_CACHE = a.jev_cache
    if a.cache_only:
        F.llm.call = cache_only(F.llm)
    W = F.world(); qs = F.H.load_set(a.set)
    for n in range(a.samples):
        t0 = time.time(); res = F.run_set(W, qs, a.cfg, n, a.threads)
        out = os.path.join(HERE, "runs", f"{a.cfg}_s{n}_{a.set}.jsonl")
        with open(out, "w", encoding="utf-8") as f:
            for r in res: f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(json.dumps({"out": out, "n": len(res), "pass2": sum(r["pass2"] for r in res), "abstain": sum(r["abstain"] for r in res),
                          "new_llm_calls": sum(not c.get("cached", True) for r in res for c in r["calls"]), "spec": sum(bool(r.get("spec")) for r in res), "jev_err": sum(bool(r.get("jev_error")) for r in res), "min": round((time.time() - t0) / 60, 1)}))

if __name__ == "__main__":
    main()
