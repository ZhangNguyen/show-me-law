import os, json
EV = r"C:\LegalRAG\data\eval"
SETS = {"dev4": ["legal_benchmark_v2.jsonl", "legal_benchmark_complex.jsonl", "holdout_blind.jsonl", "holdout2_blind.jsonl"],
        "holdout3": ["holdout3_blind.jsonl"], "holdout4": ["holdout4_blind.jsonl"]}
SETS["dev5"] = SETS["dev4"] + SETS["holdout3"] + SETS["holdout4"]
def load_set(name): return [json.loads(l) for f in SETS[name] for l in open(os.path.join(EV, f), encoding="utf-8") if l.strip()]
def load_run(p): return {r["id"]: r for r in (json.loads(l) for l in open(p, encoding="utf-8") if l.strip())}
