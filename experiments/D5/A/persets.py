"""Per sub-set (dev4 / holdout3 / holdout4) sufficiency, tokens, [ƯT] USD/q, and gains/losses vs base, from a measure.py json.
dTTFTp50 [ƯT] = 0.0737 s per 1k prompt tokens x (p50 tokens cand - p50 tokens base), non-gated questions (rubric wall model).
USD [ƯT] = in_tok*0.25e-6 + 0.00030 (out tokens + embedding + vector, = holdout4 base 0.00226 measured-token estimate minus its input part)."""
import sys, json
import numpy as np
d = json.load(open(sys.argv[1], encoding="utf-8"))
part = lambda i: "h3" if i.startswith("h3_") else "h4" if i.startswith("h4_") else "dev4"
for v in d["variants"]:
    out = []
    for name in ("dev4", "h3", "h4", "ALL"):
        rs = [r for r in d["rows"] if name == "ALL" or part(r["id"]) == name]; a = [r for r in rs if r["answerable"] and r["n_seg"]]
        t = np.mean([r[v]["tok"] for r in rs])
        ng = [r for r in rs if not r[v]["gate"]]; dt = 0.0737 * (np.percentile([r[v]["tok"] for r in ng], 50) - np.percentile([r["base"]["tok"] for r in ng], 50)) / 1000
        out.append(f"{name} {sum(r[v]['suff'] for r in a)}/{len(a)} tok {t:.0f} usd {t * 0.25e-6 + 0.0003:.5f} dTTFTp50 {dt:+.3f}s")
    g = [r["id"] for r in d["rows"] if r["answerable"] and r["n_seg"] and r[v]["suff"] and not r["base"]["suff"]]
    l = [r["id"] for r in d["rows"] if r["answerable"] and r["n_seg"] and r["base"]["suff"] and not r[v]["suff"]]
    print(f"{v}: " + " | ".join(out) + f" | +{len(g)} -{len(l)} changed {sum(r[v]['tok'] != r['base']['tok'] for r in d['rows'])}", "lost", l)
