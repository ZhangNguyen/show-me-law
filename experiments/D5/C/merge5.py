"""Concatenate <tag>_{dev4,holdout3,holdout4}.jsonl (+ judge files with the given suffix) into <tag>_dev5.jsonl. Usage: merge5.py tag [suffix]"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, "runs"); tag = sys.argv[1]; suf = sys.argv[2] if len(sys.argv) > 2 else "judge_sol"
lines, J = [], {}
for s in ("dev4", "holdout3", "holdout4"):
    p = os.path.join(R, f"{tag}_{s}.jsonl"); lines += [l for l in open(p, encoding="utf-8") if l.strip()]
    jp = p.replace(".jsonl", f".{suf}.json")
    if os.path.exists(jp): J.update(json.load(open(jp)))
open(os.path.join(R, f"{tag}_dev5.jsonl"), "w", encoding="utf-8").writelines(l if l.endswith("\n") else l + "\n" for l in lines)
json.dump(J, open(os.path.join(R, f"{tag}_dev5.{suf}.json"), "w"), indent=0)
print(tag, len(lines), "judged", len(J))
