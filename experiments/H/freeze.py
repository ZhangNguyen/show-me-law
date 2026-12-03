r"""Debate 3: freeze the final candidate -> runs/FROZEN_candidate.json (sha256 of every code file the run imports + cfg).
Check later: python freeze.py --check  (fails if any file changed)."""
import os, sys, json, hashlib, glob
HERE = os.path.dirname(os.path.abspath(__file__))
FILES = ["h_core.py", "llm.py", "judge.py", "rubric.py", "protocol.py", "suff.py"] + sorted(os.path.relpath(p, HERE) for p in glob.glob(os.path.join(HERE, "vendor", "*.py")))
P = os.path.join(HERE, "runs", "FROZEN_candidate.json")
CFG = {"EMB": "06b", "S1_HARD": 0.40, "S1_LOW": 0.57, "VERIFY": "v3", "PARSE": "v2", "QUOTE": "v2", "UNITS": "dense",
       "HEADER_CAP": 800, "SPECIAL_CAP": 1500, "SL_NB": 0, "SLICE_CAP": 1500, "TOPN": 1, "PICK_SL": 2, "PROMPT": "v2"}

def digest():
    return {f: hashlib.sha256(open(os.path.join(HERE, f), "rb").read()).hexdigest() for f in FILES}

VARIANTS = {"M2-A-final": ("e06final", CFG), "M2-A-final+C1": ("e06finalc1", {**CFG, "CHECKLIST": True}),
            "r3+v3 (mốc)": ("e06base", {k: CFG[k] for k in ("EMB", "S1_HARD", "S1_LOW", "VERIFY", "PARSE", "QUOTE", "UNITS")})}

if __name__ == "__main__":
    if "--round3" in sys.argv:  # round 3: one freeze record for the three configs scored on holdout2 (written BEFORE opening it)
        P3 = os.path.join(HERE, "runs", "FROZEN_round3.json")
        if "--check" in sys.argv:
            fz = json.load(open(P3, encoding="utf-8")); now = digest(); bad = [f for f in fz["sha256"] if now.get(f) != fz["sha256"][f]]
            assert not bad, f"changed since freeze: {bad}"; print("round-3 frozen code unchanged"); sys.exit()
        json.dump({"variants": {k: {"tag": t, "cfg": c} for k, (t, c) in VARIANTS.items()}, "sha256": digest(),
                   "note": "C1 added after the round-2 freeze with CHECKLIST off by default; e06eqchk reproduced M2-A-final dev 99/99"},
                  open(P3, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print(open(P3, encoding="utf-8").read()); sys.exit()
    if "--check" in sys.argv:
        fz = json.load(open(P)); now = digest()
        bad = [f for f in fz["sha256"] if now.get(f) != fz["sha256"][f]]
        assert not bad, f"changed since freeze: {bad}"; print("frozen code unchanged")
    else:
        json.dump({"name": "M2-A-final", "method": "M2", "tag_prefix": "e06final", "cfg": CFG, "sha256": digest(),
                   "cmd": "h_core.py --method M2 --set <set> --tag e06final --cfg '<cfg json>'; judge.py (gpt-6.1-sol); rubric.py e06final"},
                  open(P, "w"), indent=1)
        print(json.dumps(json.load(open(P)), indent=1))
