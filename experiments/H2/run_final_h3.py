r"""Debate 4, final scoring on holdout3. Written by bên B in round 2, BEFORE holdout3 was opened; it runs bên A's frozen
code in experiments\H (read-only) so both sides score the same pipeline.

3 configs from H\runs\FROZEN_d4.json (M2-A-final, M4f, M4g) x 2 samples (NONCE 0/1). Generation = gpt-6-luna, judge =
gpt-6.1-sol, both via codex (H\llm.py, 0 USD). Report per config:
  Total gốc (rubric 06 §2), Total-sửa (R1: Cost/Time only count if dPerf >= -2SE vs M2-A-final), paired SE vs M2-A-final and
  M4g vs M4f (R2, protocol.paired), context sufficiency 0-LLM (R3), labels [ĐO]/[ƯT] (R4), per category and for the group
  "văn bản mới" (question whose gold doc never appears in dev4 gold).

  python run_final_h3.py --check                         FROZEN_d4.json hashes vs current H code (opens no eval data)
  python run_final_h3.py --dry-run [--set dev]           0 LLM: hash check (warn only), print the gen/judge commands, then the
                                                         full report on EXISTING judged runs (--map, default = 3 dev configs
                                                         from debate 3) to test the maths. Refuses holdout3.
  python run_final_h3.py --run --set holdout3            the final: hash check (hard) + gen (skips existing outputs) + judge + report
  python run_final_h3.py --report --set S [--map ...]    report only
--map "M2-A-final=e06base_s{n},M4f=e06final_s{n},M4g=e06finalc1_s{n}" maps config -> run-file tag ({n} = sample).
Output: H2\runs\final_<set>.json + printed table. Python: C:\LegalRAG\experiments\C\.venv\Scripts\python.exe
"""
import os, sys, json, math, argparse, hashlib, subprocess
from collections import defaultdict
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
HDIR = r"C:\LegalRAG\experiments\H"
PY = r"C:\LegalRAG\experiments\C\.venv\Scripts\python.exe"
FROZEN = os.path.join(HDIR, "runs", "FROZEN_d4.json")
ORDER = ["M2-A-final", "M4f", "M4g"]
BASE = "M2-A-final"
SAMPLES = (0, 1)
_FIN = {"EMB": "06b", "S1_HARD": 0.40, "S1_LOW": 0.57, "VERIFY": "v3", "PARSE": "v2", "QUOTE": "v2", "UNITS": "dense",
        "HEADER_CAP": 800, "SPECIAL_CAP": 1500, "SL_NB": 0, "SLICE_CAP": 1500, "TOPN": 1, "PICK_SL": 2, "PROMPT": "v2"}
_M4F = {**_FIN, "EFFECT2": True, "XREF2": True, "XREF_MAX": 2, "XREF_CAP": 1500, "EXP_BUDGET": 4500, "XREF_RANK": True,
        "XREF_FULL": True, "WHOLE_LOW": True}
# dry-run only, while FROZEN_d4.json is missing (M4g assumed = M4f + SUBQ); the real run always uses the frozen file
PROVISIONAL = {"provisional": True, "configs": {"M2-A-final": {"tag": "d4final", "cfg": _FIN}, "M4f": {"tag": "d4m4f", "cfg": _M4F},
                                                 "M4g": {"tag": "d4m4g", "cfg": {**_M4F, "SUBQ": True}}}}
DRY_MAP ="M2-A-final=e06v3r3n{n},M4f=e06v3a_n{n},M4g=e06v3b_n{n}"  # debate-3 dev runs (2 of 3 samples), maths test only

sys.path.insert(0, os.path.join(HDIR, "vendor")); sys.path.insert(0, HDIR); sys.path.insert(0, r"C:\LegalRAG\scripts\eval")
import h_core as H, protocol as PR, rubric as RB, score as S  # noqa: E402  (bên A's modules)
assert os.path.dirname(os.path.abspath(H.__file__)) == HDIR and os.path.dirname(os.path.abspath(PR.__file__)) == HDIR
from ctxsuff import segments  # noqa: E402  (shared yardstick, H2)
DEFAULT_CFG = dict(H.CFG)  # same start state as a fresh `h_core.py --cfg` process

def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()

def check(hard):
    if not os.path.exists(FROZEN):
        msg = f"{FROZEN} chưa có (chờ bên A đóng băng)"
        if hard: sys.exit("STOP: " + msg)
        print("WARN:", msg); return None
    fz = json.load(open(FROZEN, encoding="utf-8"))
    hs = fz.get("sha256") or {}
    # keys are "H/x.py", "H2/x.py" (relative to experiments\) or absolute paths (freeze_d4.py convention)
    path = lambda f: f if os.path.isabs(f) else os.path.join(os.path.dirname(HDIR), f)
    bad = [f for f, h in hs.items() if not os.path.exists(path(f)) or sha(path(f)) != h]
    missing = [f for f in ("H/h_core.py", "H/llm.py", "H/judge.py", "H/rubric.py", "H/protocol.py") if f not in hs]
    cf = fz.get("configs", {}); names = list(cf)
    bad += [n for n, c in cf.items() if hashlib.sha256(json.dumps(c["cfg"], sort_keys=True).encode()).hexdigest() != c.get("cfg_sha256")]
    print(json.dumps({"frozen": FROZEN, "files_hashed": len(hs), "changed": bad, "core_files_not_hashed": missing, "configs": names}, ensure_ascii=False))
    ok = not bad and not missing and all(n in names for n in ORDER)
    if hard and not ok: sys.exit("STOP: frozen code/configs do not match")
    return fz

def set_cfg(cfg):
    H.CFG.clear(); H.CFG.update(DEFAULT_CFG); H.CFG.update(cfg)
    H.GP.P.update({"S1_HARD": H.CFG["S1_HARD"], "S1_LOW": H.CFG["S1_LOW"]})

def env():
    e = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1", H_JUDGE="gpt-6.1-sol"); return e

def run_files(tagpat, setname): return [os.path.join(H.OUT, f"{tagpat.format(n=n)}_M2_{setname}.jsonl") for n in SAMPLES]

def generate(fz, setname, dry):
    cmds, judge = [], []
    for name in ORDER:
        v = fz["configs"][name]
        for n, f in zip(SAMPLES, run_files(v["tag"] + "_s{n}", setname)):
            if not os.path.exists(f):
                cmds.append([PY, os.path.join(HDIR, "h_core.py"), "--method", "M2", "--set", setname, "--tag", f"{v['tag']}_s{n}",
                             "--cfg", json.dumps({**v["cfg"], "NONCE": n}, ensure_ascii=False)])
            if not os.path.exists(f.replace(".jsonl", ".judge_sol.json")): judge.append(f)
    for c in cmds:
        print("GEN", " ".join(c[1:8]), "--cfg <frozen+NONCE>", flush=True)
        if not dry: subprocess.run(c, cwd=HDIR, env=env(), check=True)
    if judge:
        print("JUDGE (sol)", len(judge), "files", flush=True)
        if not dry: subprocess.run([PY, os.path.join(HDIR, "judge.py"), *judge], cwd=HDIR, env=env(), check=True)

def suff_rows(W, gold, cfg):
    """R3 [ĐO]: 0-LLM context sufficiency with the frozen cfg (same function as ctxsuff.py)."""
    set_cfg(cfg); Q, _ = H.qembed([g["question"] for g in gold]); out = {}
    for g in gold:
        c = H.contexts(W, "M2", g["question"], Q[g["question"]]); ctx = H.T.flat("\n".join(t for _, t in c["blocks"]))
        segs = [H.T.flat(s) for s in segments(g)]
        out[g["id"]] = {"ans": bool(g["expected_context_refs"]) and bool(segs), "suff": bool(segs) and all(s in ctx for s in segs),
                        "tok": len(H.gen_prompt(g["question"], c["blocks"])) / 3}
    return out

def per_q_AJ(gold, files):
    """mean over samples of A (cite_doc_art_cov) and J/2 per answerable question, abstain-ok per unanswerable."""
    acc = defaultdict(lambda: defaultdict(list))
    for f in files:
        P = PR.load(f); J = json.load(open(f.replace(".jsonl", ".judge_sol.json")))
        for g in gold:
            p = P.get(g["id"], {"cited_refs": [], "retrieved_refs": [], "abstain": True})
            if not g["expected_context_refs"]: acc[g["id"]]["ok_unans"].append(float(not p.get("cited_refs"))); continue
            s = S.score_item(g["expected_context_refs"], p.get("cited_refs", []), p.get("retrieved_refs", []), (10,))
            acc[g["id"]]["A"].append(s["cite_doc_art_cov"]); acc[g["id"]]["J"].append(J.get(g["id"], 0) / 2)
    return {i: {k: float(np.mean(v)) for k, v in d.items()} for i, d in acc.items()}

def groups(gold):
    dev4_docs = {r["doc_number"] for g in H.load_set("dev4") for r in g["expected_context_refs"]}
    gr = defaultdict(list)
    for g in gold:
        gr["ALL"].append(g["id"]); gr["cat:" + (g.get("category") or "?")].append(g["id"])
        if any(r["doc_number"] not in dev4_docs for r in g["expected_context_refs"]): gr["văn bản mới (ngoài gold dev4)"].append(g["id"])
    return gr

def report(setname, tagmap, fz, retime):
    cfgs = {n: fz["configs"][n]["cfg"] for n in ORDER} if fz else {}
    assert len({c["EMB"] for c in cfgs.values()}) <= 1, "one World per EMB: all configs must share EMB"
    if cfgs: set_cfg(cfgs[BASE])  # HWorld() reads CFG["EMB"]: build it with the configs' embedding, not the 8b default
    gold = H.load_set(setname); W = H.HWorld(); G = groups(gold)
    files = {n: run_files(tagmap[n], setname) for n in ORDER}
    tdet = {}
    for n in ORDER:
        if retime and n in cfgs: set_cfg(cfgs[n]); tdet[n] = PR.retime(gold, cfgs[n])
    conf = {n: PR.config(gold, files[n], tdet.get(n)) for n in ORDER}
    suff = {}
    for n in ORDER:
        if n in cfgs: suff[n] = suff_rows(W, gold, cfgs[n])
    aj = {n: per_q_AJ(gold, files[n]) for n in ORDER}
    out = {"set": setname, "n": len(gold), "map": tagmap, "files": files, "retimed": bool(tdet),
           "script_sha256": sha(os.path.abspath(__file__)), "frozen_sha256": fz.get("sha256") if fz else None,
           "labels": {"Perf, A, J, suff, tokens": "[ĐO]", "Cost, Time, Total, Total-sửa": "[ƯT] (giá flash-lite, token=ký tự/3, độ trễ giả định)"},
           "configs": {}, "paired": {}, "groups": {}}
    for n in ORDER:
        c = conf[n]; mq = c["mean_q"]
        a = np.array([v for k, v in mq.values() if k == "a"]); u = np.array([v for k, v in mq.values() if k == "u"])
        se_perf = math.sqrt(a.var(ddof=1) / len(a) + (u.var(ddof=1) / len(u) if len(u) > 1 else 0))
        out["configs"][n] = {"Perf": round(float(np.mean(c["perf_s"])), 3), "Cost": round(float(np.mean(c["cost_s"])), 3),
                             "Time": round(float(np.mean(c["time_s"])), 3), "Total": round(float(np.mean(c["total_s"])), 3),
                             "Total_samples": [round(float(x), 3) for x in c["total_s"]], "Perf_samples": [round(float(x), 3) for x in c["perf_s"]],
                             "usd_q": round(float(np.mean(c["usd_s"])), 6), "se_Total_abs": round(0.5 * se_perf, 3),
                             "in_tok_gen_mean": round(float(np.mean([call["in_chars"] / 3 for f in files[n] for x in PR.load(f).values()
                                                                     for call in x.get("calls", []) if call.get("kind") == "gen"] or [0])))}
        if n in suff:
            r = suff[n]; ans = [i for i in r if r[i]["ans"]]
            out["configs"][n]["suff"] = f"{sum(r[i]['suff'] for i in ans)}/{len(ans)}"
            out["configs"][n]["ctx_tok_mean_p90"] = [int(np.mean([v["tok"] for v in r.values()])), int(np.percentile([v["tok"] for v in r.values()], 90))]
    b = out["configs"][BASE]
    for base, cand in ((BASE, "M4f"), (BASE, "M4g"), ("M4f", "M4g")):
        p = PR.paired(conf[base], conf[cand]); out["paired"][f"{cand} vs {base}"] = p
    for n in ORDER:  # R1 relative to M2-A-final
        c = out["configs"][n]
        if n == BASE: c["R1_pass"], c["Total_sua"] = True, c["Total"]; continue
        p = out["paired"][f"{n} vs {BASE}"]; ok = p["dPerf"] >= -2 * p["se_Perf"]
        c["R1_pass"] = ok; c["Total_sua"] = c["Total"] if ok else round(0.5 * c["Perf"] + 0.25 * b["Cost"] + 0.25 * b["Time"], 3)
    for gname, ids in sorted(G.items()):
        row = {"n": len(ids), "n_ans": sum(1 for g in gold if g["id"] in ids and g["expected_context_refs"])}
        for n in ORDER:
            mq = conf[n]["mean_q"]; A = aj[n]
            row[n] = {"perf_q_mean": round(float(np.mean([mq[i][1] for i in ids])), 3),
                      "A": round(float(np.mean([A[i]["A"] for i in ids if "A" in A[i]] or [np.nan])), 3),
                      "J": round(float(np.mean([A[i]["J"] for i in ids if "J" in A[i]] or [np.nan])), 3)}
            if n in suff: row[n]["suff"] = f"{sum(suff[n][i]['suff'] for i in ids if suff[n][i]['ans'])}/{sum(suff[n][i]['ans'] for i in ids)}"
        for cand in ("M4f", "M4g"):  # paired per-question Perf-contribution diff in the group (answerable and unanswerable mixed: descriptive only)
            d = np.array([conf[cand]["mean_q"][i][1] - conf[BASE]["mean_q"][i][1] for i in ids])
            row[f"d_{cand}"] = f"{d.mean():+.3f} ± {d.std(ddof=1) / math.sqrt(len(d)):.3f}" if len(d) > 1 else f"{d.mean():+.3f}"
        out["groups"][gname] = row
    p = os.path.join(HERE, "runs", f"final_{setname}.json")
    json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\n== {setname} (n={len(gold)}) -> {p}")
    if any(tagmap[n] != fz["configs"][n]["tag"] + "_s{n}" for n in ORDER if fz and n in fz.get("configs", {})):
        print("NOTE --map: run files are NOT the frozen configs; suff/token columns are the frozen configs (maths test only)")
    print("config | Perf[ĐO] | Cost[ƯT] | Time[ƯT] | Total gốc ± SE | Total-sửa (R1) | đủ ngữ cảnh[ĐO] | token ctx TB/p90 | Total mẫu")
    for n in ORDER:
        c = out["configs"][n]
        print(f"{n} | {c['Perf']} | {c['Cost']} | {c['Time']} | {c['Total']} ± {c['se_Total_abs']} | {c['Total_sua']}{'' if c['R1_pass'] else ' (R1 trượt)'}"
              f" | {c.get('suff', '-')} | {c.get('ctx_tok_mean_p90', '-')} | {c['Total_samples']}")
    for k, v in out["paired"].items():
        print(f"{k}: dPerf {v['dPerf']:+} ± {v['se_Perf']} ({v['verdict_Perf']}); dTotal {v['dTotal']:+} ± {v['se_Total']} ({v['verdict_Total']})")
    for gname, row in out["groups"].items():
        print(gname, json.dumps(row, ensure_ascii=False))
    return out

def main():
    ap = argparse.ArgumentParser()
    m = ap.add_mutually_exclusive_group(required=True)
    for f in ("--check", "--dry-run", "--run", "--report"): m.add_argument(f, action="store_true")
    ap.add_argument("--set", default=None); ap.add_argument("--map", default=None); ap.add_argument("--no-retime", action="store_true")
    a = ap.parse_args()
    if a.check: check(hard=True); return
    if a.dry_run:
        setname = a.set or "dev"
        assert "holdout3" not in setname, "dry-run never touches holdout3"
        fz = check(hard=False) or PROVISIONAL
        generate(fz, setname, dry=True)
        tagmap = dict(kv.split("=", 1) for kv in (a.map or DRY_MAP).split(","))
        report(setname, tagmap, fz, retime=False)  # mapped runs were made with other cfgs: no re-timing
        return
    setname = a.set or "holdout3"
    fz = check(hard=a.run or "holdout3" in setname)
    if a.run: generate(fz, setname, dry=False)
    tagmap = dict(kv.split("=", 1) for kv in a.map.split(",")) if a.map else {n: fz["configs"][n]["tag"] + "_s{n}" for n in ORDER}
    report(setname, tagmap, fz, retime=not a.no_retime and not a.map)

if __name__ == "__main__":
    main()
