r"""Freeze: sha256 of every file that decides a final answer/score + the three configs -> FROZEN_d6.json.
  python freeze.py          write FROZEN_d6.json
  python freeze.py --check  exit 1 if anything differs (run_final.py --final calls verify())"""
import os, sys, json, hashlib, glob
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "FROZEN_d6.json")
FILES = [os.path.join(HERE, f) for f in ("final_core.py", "run_final.py", "score_final.py", "freeze.py", "llm.py", "cfg_A3.json")] + \
        [r"C:\LegalRAG\experiments\D6\common\jev.py"] + \
        [r"C:\LegalRAG\experiments\H\h_core.py", r"C:\LegalRAG\experiments\H\runs\FROZEN_d4.json"] + \
        sorted(glob.glob(r"C:\LegalRAG\experiments\H\vendor\*.py")) + \
        [r"C:\LegalRAG\experiments\H2\judge.py", r"C:\LegalRAG\experiments\H2\protocol.py", r"C:\LegalRAG\experiments\H2\rubric.py",
         r"C:\LegalRAG\scripts\eval\score.py", r"C:\LegalRAG\data\index\bge-m3\vectors.npy"]
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()

def snapshot():
    import final_core as F
    cfgs = json.loads(json.dumps(F.CONFIGS, sort_keys=True, ensure_ascii=False))  # D6: every config field (incl. Jev params) is hashed
    return {"files": {os.path.relpath(p, r"C:\LegalRAG"): sha(p) for p in FILES},
            "configs": cfgs, "configs_sha256": hashlib.sha256(json.dumps(cfgs, sort_keys=True, ensure_ascii=False).encode()).hexdigest(),
            "frozen_M2_A_final_cfg": F.FROZEN_M2, "models": {"gen": "gpt-6-luna (codex, effort low)", "judge": "gpt-6.1-sol (codex)", "embedding": "bge-m3 (Ollama)"},
            "samples": 2, "refs": "expand", "threads_max": 3}

def verify():
    if not os.path.exists(OUT): return ["FROZEN_d6.json missing"]
    old, new = json.load(open(OUT, encoding="utf-8")), snapshot()
    return [k for k in set(old["files"]) | set(new["files"]) if old["files"].get(k) != new["files"].get(k)] + \
           (["configs"] if old["configs_sha256"] != new["configs_sha256"] else [])

if __name__ == "__main__":
    sys.path.insert(0, HERE)
    if "--check" in sys.argv:
        bad = verify(); print("OK" if not bad else f"DIFF {bad}"); sys.exit(1 if bad else 0)
    json.dump(snapshot(), open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("wrote", OUT)
