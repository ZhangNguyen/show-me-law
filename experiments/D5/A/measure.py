r"""0-LLM yardstick (same definition as H2/ctxsuff.py and runs/complex/diag.py): a question is 'sufficient' when every gold
source_excerpt segment (flat-normalised, split on ' | ' and '...', >= 8 chars) is inside the context; tokens = prompt chars/3.
Usage: measure.py <set> <out.json> name='{"FLAG":..}' [name2='{...}' ...]     (name base='{}' = frozen M2-A-final, bge-m3)"""
import sys, json, time
import numpy as np
import a_core as A

def run(setname, variants):
    W = A.world(); qs = A.H.load_set(setname); Q = A.qembed_bge([x["question"] for x in qs]); rows = {x["id"]: {"id": x["id"], "cat": x.get("category", ""),
            "answerable": bool(x["expected_context_refs"]), "n_seg": len(A.segments(x))} for x in qs}
    for name, extra in variants.items():
        A.set_cfg(extra)
        for x in qs:
            q = x["question"]; t0 = time.perf_counter(); c = A.contexts(W, q, Q[q]); dt = time.perf_counter() - t0
            ctx = A.T.flat("\n".join(t for _, t in c["blocks"])); segs = A.segments(x); hit = [s in ctx for s in segs]
            rows[x["id"]][name] = {"suff": bool(segs) and all(hit), "n_hit": sum(hit), "tok": round(len(A.H.gen_prompt(q, c["blocks"])) / 3),
                                   "sel": [W.dk[k]["so_hieu"] for k in c["sel"]], "ms": round(dt * 1000, 1),
                                   "gate": A.GP.gate(W, q, c["sel"], c["s1"])}
    return list(rows.values())

def summary(rows, names):
    ans = [r for r in rows if r["answerable"] and r["n_seg"]]
    out = {}
    for n in names:
        out[n] = {"suff": f"{sum(r[n]['suff'] for r in ans)}/{len(ans)}", "tok_mean": round(float(np.mean([r[n]["tok"] for r in rows]))),
                  "tok_p90": round(float(np.percentile([r[n]["tok"] for r in rows], 90))), "ms_p50": round(float(np.median([r[n]["ms"] for r in rows])), 1),
                  "by_cat": {c: f"{sum(r[n]['suff'] for r in ans if r['cat'] == c)}/{sum(r['cat'] == c for r in ans)}" for c in sorted({r['cat'] for r in ans})}}
    return out

if __name__ == "__main__":
    setname, outp = sys.argv[1], sys.argv[2]
    variants = {a.split("=", 1)[0]: json.loads(a.split("=", 1)[1]) for a in sys.argv[3:]} or {"base": {}}
    rows = run(setname, variants)
    s = summary(rows, list(variants))
    json.dump({"set": setname, "variants": variants, "summary": s, "rows": rows}, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    for n, v in s.items(): print(n, json.dumps(v, ensure_ascii=False))
