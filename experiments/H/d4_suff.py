r"""Debate 4 (M4), 0 LLM: context sufficiency on dev4 (= v2 + complex + holdout + holdout2) per category + input tokens,
for named configs; --why lists each insufficient question with the missing gold segment's location (doc / node) and
whether that doc was selected. Run: python d4_suff.py [--why CONFIG] [--only C1,C2]
"""
import os, sys, json, argparse
from collections import defaultdict
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h_core as H
T = H.T

FINAL = {"EMB": "06b", "S1_HARD": 0.40, "S1_LOW": 0.57, "VERIFY": "v3", "PARSE": "v2", "QUOTE": "v2", "UNITS": "dense",
         "HEADER_CAP": 800, "SPECIAL_CAP": 1500, "SL_NB": 0, "SLICE_CAP": 1500, "TOPN": 1, "PICK_SL": 2, "PROMPT": "v2"}
CONFIGS = {"final": {},
           "eff2": {"EFFECT2": True},
           "xref2": {"XREF2": True},
           "appx": {"APPX": True},
           "whole": {"WHOLE_LOW": True},
           "slot2": {"TOPN_MULTI": 2},
           "eff2+xref2": {"EFFECT2": True, "XREF2": True},
           "M4a": {"EFFECT2": True, "XREF2": True, "APPX": True},
           "M4b": {"EFFECT2": True, "XREF2": True, "APPX": True, "TOPN_MULTI": 2},
           "r3ref": {"HEADER_CAP": 1500, "SPECIAL_CAP": 2500, "SL_NB": 1, "SLICE_CAP": 2500, "TOPN": 2, "PICK_SL": 3},
           "M4d": {"EFFECT2": True, "XREF2": True, "WHOLE_LOW": True},
           "M4d_cap1500": {"EFFECT2": True, "XREF2": True, "WHOLE_LOW": True, "XREF_CAP": 1500, "EXP_BUDGET": 4500},
           "M4d_cap1000": {"EFFECT2": True, "XREF2": True, "WHOLE_LOW": True, "XREF_CAP": 1000, "EXP_BUDGET": 3000},
           "M4d_max2": {"EFFECT2": True, "XREF2": True, "WHOLE_LOW": True, "XREF_MAX": 2, "XREF_CAP": 1500, "EXP_BUDGET": 4500},
           "M4e": {"EFFECT2": True, "XREF2": True, "WHOLE_LOW": True, "XREF_MAX": 2, "XREF_CAP": 1500, "EXP_BUDGET": 4500, "XREF_RANK": True},
           "M4f": {"EFFECT2": True, "XREF2": True, "WHOLE_LOW": True, "XREF_MAX": 2, "XREF_CAP": 1500, "EXP_BUDGET": 4500, "XREF_RANK": True, "XREF_FULL": True},
           "M4f_rel20": {"EFFECT2": True, "XREF2": True, "WHOLE_LOW": True, "XREF_MAX": 2, "XREF_CAP": 1500, "EXP_BUDGET": 4500, "XREF_RANK": True, "XREF_FULL": True, "DELTA_REL": 0.20},
           "M4f_rel30": {"EFFECT2": True, "XREF2": True, "WHOLE_LOW": True, "XREF_MAX": 2, "XREF_CAP": 1500, "EXP_BUDGET": 4500, "XREF_RANK": True, "XREF_FULL": True, "DELTA_REL": 0.30},
           "M4f-noEFF": {"XREF2": True, "WHOLE_LOW": True, "XREF_MAX": 2, "XREF_CAP": 1500, "EXP_BUDGET": 4500, "XREF_RANK": True, "XREF_FULL": True},
           "M4f-noXREF": {"EFFECT2": True, "WHOLE_LOW": True},
           "M4f-noWHOLE": {"EFFECT2": True, "XREF2": True, "XREF_MAX": 2, "XREF_CAP": 1500, "EXP_BUDGET": 4500, "XREF_RANK": True, "XREF_FULL": True},
           "M4c": {"EFFECT2": True, "XREF2": True, "APPX": True, "TOPN_MULTI": 2, "WHOLE_LOW": True}}

def locate(W, seg):
    for k, t in W.trees.items():
        for n in t["nodes"]:
            if n["kind"] not in ("subsec",) and seg in H.nflat(n):
                return W.dk[k]["so_hieu"], n["kind"], (n["path"] or n["label"])[:60]
    return None, None, None

def run(W, qs, Q, cfg, why=False):
    H.CFG.clear(); H.CFG.update(DEFAULT); H.CFG.update(FINAL); H.CFG.update(cfg)
    ok, n, tok = defaultdict(int), defaultdict(int), []
    fails = []
    for x in qs:
        c = H.contexts(W, "M2", x["question"], Q[x["question"]]); ctx = T.flat("\n".join(t for _, t in c["blocks"]))
        tok.append(len(ctx) / 3 + 300)  # + fixed prompt overhead (~300 tok) so this tracks LLM input tokens
        if not x["expected_context_refs"]: continue
        segs = [T.flat(s) for s in (x.get("source_excerpt") or "").split(" | ") if s.strip()]
        miss = [s for s in segs if s not in ctx]
        src = "SRC_holdout" if x["id"].startswith("ho_") else "SRC_holdout2" if x["id"].startswith("h2_") else "SRC_dev_old"
        for k in ("ALL", x.get("category", ""), src): ok[k] += not miss; n[k] += 1
        if miss and why:
            sel = {W.dk[k]["so_hieu"] for k in c["sel"]}
            fails.append((x["id"], x.get("category", ""), [(locate(W, s), locate(W, s)[0] in sel) for s in miss], sorted(sel)))
    return {"suff": {k: f"{ok[k]}/{n[k]}" for k in n}, "tok_mean": int(np.mean(tok)), "tok_p90": int(np.percentile(tok, 90))}, fails

def main():
    global DEFAULT
    ap = argparse.ArgumentParser(); ap.add_argument("--why", default=None); ap.add_argument("--only", default=None)
    a = ap.parse_args()
    H.CFG.update(FINAL); DEFAULT = dict(H.CFG)
    qs = H.load_set("dev4"); W = H.HWorld(); Q, _ = H.qembed([x["question"] for x in qs])
    out = {}
    for name, cfg in CONFIGS.items():
        if a.only and name not in a.only.split(","): continue
        r, fails = run(W, qs, Q, cfg, why=(name == a.why))
        out[name] = {"cfg": cfg, **r}; print(name, json.dumps(r, ensure_ascii=False), flush=True)
        for f in fails: print("   MISS", f[0], f[1], "| sel", f[3], "|", [(loc, "SELECTED" if s else "not-selected") for loc, s in f[2]])
    json.dump(out, open(os.path.join(H.OUT, "d4_suff.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

if __name__ == "__main__" and "--diag" not in sys.argv:
    main()

def diagnose():
    """--diag: for each insufficient question (doc selected), is the missing Điều (a) mentioned in context as 'Điều N',
    (b) at which dense unit rank inside its doc, (c) mentioned with 'này' (internal reference)?"""
    import re
    H.CFG.update(FINAL); global DEFAULT; DEFAULT = dict(H.CFG)
    qs = H.load_set("dev4"); W = H.HWorld(); Q, _ = H.qembed([x["question"] for x in qs])
    for x in qs:
        if not x["expected_context_refs"]: continue
        c = H.contexts(W, "M2", x["question"], Q[x["question"]]); raw = "\n".join(t for _, t in c["blocks"]); ctx = T.flat(raw)
        for s in [T.flat(s) for s in (x.get("source_excerpt") or "").split(" | ") if s.strip()]:
            if s in ctx: continue
            so, kind, path = locate(W, s); k = H.E.norm_num(so) if so else None
            if k not in c["sel"]: print("DOCMISS", x["id"], so, path); continue
            art = next((n["article"] for n in W.trees[k]["nodes"] if n["kind"] not in ("subsec",) and s in H.nflat(n)), "")
            num = re.sub(r"\D", "", art) if art else ""
            mentions = [m.group(0) for m in re.finditer(rf"(?:khoản \d+ )?Điều {num}\b[^.\n]{{0,25}}", raw)] if num else []
            urank = next((i for i, u in enumerate([u for u in c["units"] if u[0] == k]) if u[1] == art), None)
            print("NODEMISS", x["id"], so, kind, path, "| unit rank in doc:", urank, "| mentions:", mentions[:3], "| seglen", len(s))

if __name__ == "__main__" and "--diag" in sys.argv:
    diagnose()
