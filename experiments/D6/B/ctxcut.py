r"""D6/B round 2, 0 LLM: pass-1 context token cuts. For each knob set (applied to pass 1 only), on dev6 answerable q:
context sufficiency (all source_excerpt segments present) and mean prompt chars -> USD saving [ƯT, rubric: chars/3 * 0.25e-6].
Reports per split (cal = dev4+holdout3, test = holdout4+holdout5) and holdout5 alone.  python ctxcut.py [--only a,b]"""
import os, sys, json, argparse
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "k1"))
import final_core as F
from diag import suff
H = F.H
SUBS = ("dev4", "holdout3", "holdout4", "holdout5")
KNOBS = {
    "K1": {},
    "UC4000": {"UNIT_CAP": 4000}, "UC3000": {"UNIT_CAP": 3000}, "UC2000": {"UNIT_CAP": 2000},
    "TOP1_4": {"TOP1": 4}, "TOP1_3": {"TOP1": 3},
    "SH8000": {"SHORT": 8000, "SHORT2": 8000}, "SH6000": {"SHORT": 6000, "SHORT2": 6000}, "SH2_6000": {"SHORT2": 6000},
    "HDR400": {"HEADER_CAP": 400}, "SPC800": {"SPECIAL_CAP": 800},
    "SL1": {"PICK_SL": 1}, "SL0": {"PICK_SL": 0},
    "UC3000_TOP1_4": {"UNIT_CAP": 3000, "TOP1": 4},
    "UC3000_SH8000": {"UNIT_CAP": 3000, "SHORT": 8000, "SHORT2": 8000},
    "UC2500_SH8000_SL1": {"UNIT_CAP": 2500, "SHORT": 8000, "SHORT2": 8000, "PICK_SL": 1},
}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--only", default=""); a = ap.parse_args()
    W = F.world(); data = {s: H.load_set(s) for s in SUBS}
    Q = F.qembed_bge([x["question"] for s in SUBS for x in data[s]])
    res = {}
    for name, kn in KNOBS.items():
        if a.only and name not in a.only.split(","): continue
        F.set_cfg(kn); st = defaultdict(lambda: [0, 0, 0.0, 0]); per = {}
        for s in SUBS:
            for x in data[s]:
                c = F.ctx(W, x["question"], Q[x["question"]]); p = len(H.gen_prompt(x["question"], c["blocks"]))
                ok = suff(c["blocks"], x) if x["expected_context_refs"] else None; per[x["id"]] = (ok, p)
                for g in ("dev6", "cal" if s in ("dev4", "holdout3") else "test", s):
                    st[g][2] += p; st[g][3] += 1
                    if ok is not None: st[g][0] += ok; st[g][1] += 1
        F.set_cfg({})
        res[name] = {"knobs": kn, "per": per, **{g: {"suff": f"{v[0]}/{v[1]}", "prompt_chars": round(v[2] / v[3])} for g, v in st.items()}}
        base = res.get("K1")
        line = {g: (res[name][g]["suff"], res[name][g]["prompt_chars"]) for g in ("dev6", "cal", "test", "holdout5")}
        if base and name != "K1":
            lost = [i for i in per if base["per"][i][0] and per[i][0] is False]
            line["usd_saved_pass1_h5"] = round((base["holdout5"]["prompt_chars"] - res[name]["holdout5"]["prompt_chars"]) / 3 * 0.25e-6, 6)
            line["lost_suff"] = lost
        print(name, json.dumps(line, ensure_ascii=False), flush=True)
    json.dump(res, open(os.path.join(HERE, "ctxcut.json"), "w", encoding="utf-8"), ensure_ascii=False)

if __name__ == "__main__":
    main()
