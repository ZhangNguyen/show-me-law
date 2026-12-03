r"""Debate 4 / A round 2: freeze M2-A-final, M4f, M4g BEFORE any LLM run of round 2 and before holdout3 is opened.
Writes runs/FROZEN_d4.json = cfg of each config + sha256 of every code file that builds contexts / generates / judges /
scores / measures (H + the shared 0-LLM yardstick in H2) + the measured 0-LLM result of each config.
Check later:  python freeze_d4.py --check   (exit 1 if any file or cfg changed; also re-hashes the cfg block)
"""
import os, sys, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from freeze import FILES, CFG as M2_FINAL
H2 = os.path.join(os.path.dirname(HERE), "H2")
CODE = [os.path.join(HERE, f) for f in FILES + ["d4_suff.py", "d4_paired.py", "freeze_d4.py"]] + \
       [os.path.join(H2, f) for f in ("ctxsuff.py", "protocol.py")] + [r"C:\LegalRAG\scripts\eval\score.py"]
P = os.path.join(HERE, "runs", "FROZEN_d4.json")
M4 = {"EFFECT2": True, "XREF2": True, "XREF_MAX": 2, "XREF_CAP": 1500, "EXP_BUDGET": 4500, "XREF_RANK": True, "XREF_FULL": True, "WHOLE_LOW": True}
SUBQ = {"SUBQ": True, "SUBQ_CAP": 9000, "SUBQ_MAXDOCS": 5}  # B's pre-set values (debate4/B_round1.md), not swept
CONFIGS = {"M2-A-final": {"tag": "e06final", "cfg": M2_FINAL},
           "M4f": {"tag": "e06m4f", "cfg": {**M2_FINAL, **M4}},
           "M4g": {"tag": "e06m4g", "cfg": {**M2_FINAL, **M4, **SUBQ}}}
CTX = {"M2-A-final": "ctx_final.json", "M4f": "ctx_m4f.json", "M4g": "ctx_m4g.json"}

def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def digest(): return {os.path.relpath(p, os.path.dirname(HERE)).replace("\\", "/") if p.startswith(os.path.dirname(HERE)) else p: sha(p) for p in CODE}
def cfg_hash(c): return hashlib.sha256(json.dumps(c, sort_keys=True).encode()).hexdigest()

def measured(name):
    rows = json.load(open(os.path.join(HERE, "runs", "d4r2", CTX[name]), encoding="utf-8"))["rows"]
    ans = [r for r in rows if r["answerable"] and r["n_seg"]]; t = sorted(r["in_tok"] for r in rows)
    return {"suff_dev4": f"{sum(r['suff'] for r in ans)}/{len(ans)}", "in_tok_mean": round(sum(t) / len(t)), "in_tok_p90": t[int(0.9 * len(t))],
            "ctx_file": "experiments/H/runs/d4r2/" + CTX[name], "ctx_sha256": sha(os.path.join(HERE, "runs", "d4r2", CTX[name]))}

if __name__ == "__main__":
    if "--check" in sys.argv:
        fz = json.load(open(P, encoding="utf-8")); now = digest()
        bad = [f for f in fz["sha256"] if now.get(f) != fz["sha256"][f]]
        bad += [n for n, c in fz["configs"].items() if cfg_hash(c["cfg"]) != c["cfg_sha256"] or c["cfg"] != CONFIGS[n]["cfg"]]
        if bad: print("CHANGED since freeze:", bad); sys.exit(1)
        print("FROZEN_d4 OK:", len(fz["sha256"]), "files,", len(fz["configs"]), "configs unchanged"); sys.exit()
    assert not os.path.exists(P) or "--force" in sys.argv, "already frozen; use --check"
    json.dump({"note": "debate 4 round 2 (A). Frozen before round-2 LLM runs and before holdout3 is opened. "
                       "Context built by H/h_core.py (method M2); 0-LLM yardstick = H2/ctxsuff.py --code H, set dev4.",
               "configs": {n: {**c, "cfg_sha256": cfg_hash(c["cfg"]), "measured_0llm": measured(n)} for n, c in CONFIGS.items()},
               "sha256": digest(),
               "cmd": {"ctx": "python experiments/H2/ctxsuff.py --set <set> --code C:\\LegalRAG\\experiments\\H --cfg '<cfg json>' --out <out>",
                       "llm": "python experiments/H/h_core.py --method M2 --set <set> --tag <tag> --cfg '<cfg json>'; judge.py; rubric.py",
                       "check": "python experiments/H/freeze_d4.py --check"}},
              open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(open(P, encoding="utf-8").read()[:1500])
