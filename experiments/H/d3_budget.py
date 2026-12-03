r"""Debate 3 / A round 1 (0 LLM): context budget sweep for M2 on DEV only.
Metric = context sufficiency (every gold source_excerpt segment, flat-normalised, is inside the context; F/G method) +
context tokens (chars/3). Baseline = r3 config; must reproduce runs/e06r3_M2_dev.jsonl context_chars.
Run: python d3_budget.py  -> runs/d3_budget.json
"""
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h_core as H
T = H.T

BASE = {"EMB": "06b", "S1_HARD": 0.40, "S1_LOW": 0.57, "VERIFY": "v2", "PARSE": "v2", "QUOTE": "v2", "UNITS": "dense"}
SWEEP = {
    "r3": {},
    "unit3000": {"UNIT_CAP": 3000},
    "short2_6k": {"SHORT2": 6000},
    "hdr800": {"HEADER_CAP": 800, "SPECIAL_CAP": 1500},
    "slice_nb0": {"SL_NB": 0, "SLICE_CAP": 1500},
    "topn1": {"TOPN": 1},
    "pick2": {"PICK_SL": 2},
    "B1": {"UNIT_CAP": 3000, "SHORT2": 6000, "HEADER_CAP": 800, "SPECIAL_CAP": 1500},
    "B2": {"UNIT_CAP": 3000, "SHORT2": 6000, "HEADER_CAP": 800, "SPECIAL_CAP": 1500, "SL_NB": 0, "SLICE_CAP": 1500},
    "C1": {"HEADER_CAP": 800, "SPECIAL_CAP": 1500, "SL_NB": 0, "SLICE_CAP": 1500, "TOPN": 1, "PICK_SL": 2},
    "C2": {"HEADER_CAP": 800, "SPECIAL_CAP": 1500, "SL_NB": 0, "SLICE_CAP": 1500, "TOPN": 1, "PICK_SL": 2, "UNIT_CAP": 4000},
    "C3": {"HEADER_CAP": 800, "SPECIAL_CAP": 1500, "SL_NB": 0, "SLICE_CAP": 1500, "TOPN": 1, "PICK_SL": 2, "SHORT2": 6000, "SHORT": 9000},
    "C4": {"HEADER_CAP": 800, "SPECIAL_CAP": 1500, "SL_NB": 0, "SLICE_CAP": 1500, "TOPN": 1, "PICK_SL": 2, "MAXDOCS": 3},
    "B3": {"UNIT_CAP": 2500, "SHORT": 9000, "SHORT2": 5000, "HEADER_CAP": 800, "SPECIAL_CAP": 1200, "SL_NB": 0, "SLICE_CAP": 1500},
}

def main():
    H.CFG.update(BASE); H.GP.P.update({"S1_HARD": 0.40, "S1_LOW": 0.57})
    qs = H.load_set("dev"); W = H.HWorld(); Q, _ = H.qembed([x["question"] for x in qs])
    ref = {json.loads(l)["id"]: json.loads(l)["context_chars"] for l in open(os.path.join(H.OUT, "e06r3_M2_dev.jsonl"), encoding="utf-8")}
    out = {}; DEFAULT = dict(H.CFG)
    for name, cfg in SWEEP.items():
        H.CFG.clear(); H.CFG.update(DEFAULT); H.CFG.update(cfg)
        ok, tok, mism = 0, [], 0
        n = 0
        for x in qs:
            c = H.contexts(W, "M2", x["question"], Q[x["question"]]); ctx = "\n".join(t for _, t in c["blocks"])
            tok.append(len(ctx) / 3)
            if name == "r3" and abs(sum(len(t) for _, t in c["blocks"]) - ref[x["id"]]) > 0: mism += 1
            if not x["expected_context_refs"]: continue
            n += 1; segs = [T.flat(s) for s in x["source_excerpt"].split(" | ") if s.strip()]
            fc = T.flat(ctx); ok += all(s in fc for s in segs)
        out[name] = {"cfg": cfg, "suff": f"{ok}/{n}", "tok_mean": int(np.mean(tok)), "tok_p50": int(np.median(tok)), "tok_p90": int(np.percentile(tok, 90))}
        if name == "r3": out[name]["reproduce_mismatch"] = mism
        print(name, out[name], flush=True)
    json.dump(out, open(os.path.join(H.OUT, "d3_budget.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
