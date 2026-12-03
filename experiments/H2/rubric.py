r"""H: rubric /10 of 06 §2 (pre-registered). Perf from score.py + judge; Cost/Time estimated from measured tokens/timings.
Run: python rubric.py r0 [r1 ...]   -> prints table, writes runs/rubric_<tag>.json
"""
import os, sys, json, math
import numpy as np
sys.path.insert(0, r"C:\LegalRAG\scripts\eval"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import score as S, h_core

PIN, POUT, PEMB, PVEC = 0.25e-6, 1.50e-6, 0.0118e-6, 1024 * 0.01e-6   # USD per token / per query (06 §2.2)
T_VEC = 0.05                                                           # s, [ƯT]
# query-embedding latency added to p50 / p90 of T (06 §2.3, amended after the orchestrator switched the main embedding):
#  8b  = qwen3-embedding-8b via OpenRouter, single-query latency MEASURED from the dev machine (experiments/C/exp8_latency.json,
#        n=68: p50 3.345 s, p95 8.017 s; p95 used for p90 = conservative). Cost measured there: 2.757e-5 USD / 68 queries.
#  06b = qwen3-embedding-0.6b on Workers AI: 0.15 s [ƯT], 0.0118 USD/M tokens.
EMB = {"8b": {"t50": 3.345, "t90": 8.017, "usd": 2.757e-5 / 68}, "06b": {"t50": 0.15, "t90": 0.15, "usd": None}}
def wall(in_tok, out_tok): return 1.80 + 0.0737 * in_tok / 1000 + 5.59 * out_tok / 1000  # D round 3 fit [ƯT]
INGEST_PENALTY = {"M1": 0.0, "M2": 0.0, "M3": 0.0}

def rubric(tag, method, setname, emb=None):
    emb = emb or ("06b" if tag.startswith("e06") else "8b")
    p = os.path.join(h_core.OUT, f"{tag}_{method}_{setname}.jsonl")
    if not os.path.exists(p): return None
    gold = h_core.load_set(setname); G = {g["id"]: g for g in gold}
    pred = [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
    jp = p.replace(".jsonl", ".judge_sol.json" if os.environ.get("H_JUDGE", "gpt-6.1-sol") != "gpt-6-luna" else ".judge.json"); J = json.load(open(jp)) if os.path.exists(jp) else None
    res, _ = S.score(gold, pred)
    al = res["ALL"]; un = res.get("unanswerable", {"abstain_no_cite": float("nan")})
    ans = [x for x in pred if G[x["id"]]["expected_context_refs"]]
    false_abs = sum(bool(x.get("abstain")) for x in ans) / len(ans)
    U = 0.5 * un["abstain_no_cite"] + 0.5 * (1 - false_abs)
    Jm = (sum(J.values()) / (2 * len(J))) if J else float("nan")
    A, B, R = al["cite_doc_art_cov"], al["cite_doc_art_cl_cov"], al["recall@10_doc_art"]
    perf = 10 * (0.25 * A + 0.15 * B + 0.10 * R + 0.15 * U + 0.35 * Jm)
    costs, times, ttft, tin = [], [], [], []
    em = EMB[emb]
    for x in pred:
        c = (em["usd"] if em["usd"] is not None else PEMB * len(G[x["id"]]["question"]) / 3) + PVEC
        t = x.get("t_det_ms", 0) / 1000 + T_VEC; tf = t
        for call in x.get("calls", []):
            i, o = call["in_chars"] / 3, call["out_chars"] / 3
            c += i * PIN + o * POUT; t += wall(i, o); tf += wall(i, o) - (5.59 * o / 1000 if call["kind"] == "gen" else 0)
            if call["kind"] == "gen": tin.append(i)
        costs.append(c); times.append(t); ttft.append(tf)
    cmean = float(np.mean(costs))
    p50, p90 = float(np.percentile(times, 50)) + em["t50"], float(np.percentile(times, 90)) + em["t90"]
    ttft = [v + em["t50"] for v in ttft]
    cost10 = max(0.0, min(10.0, 10 - 2 * math.log2(cmean / 0.001))) - INGEST_PENALTY[method]
    tstar = 0.5 * p50 + 0.5 * p90; time10 = max(0.0, min(10.0, 12 - tstar))
    total = 0.5 * perf + 0.25 * cost10 + 0.25 * time10
    cat = {c: {k: round(v, 3) for k, v in r.items() if k in ("n", "cite_doc_art_cov", "cite_doc_art_cl_cov", "recall@10_doc_art", "abstain_no_cite")}
           for c, r in res.items()}
    return {"tag": tag, "emb": emb, "method": method, "set": setname, "n": len(pred), "errors": sum("error" in x for x in pred),
            "A": round(A, 3), "B": round(B, 3), "R": round(R, 3), "U_unans": round(un["abstain_no_cite"], 3), "false_abs": round(false_abs, 3),
            "U": round(U, 3), "J": round(Jm, 3), "Perf": round(perf, 2), "usd_q": round(cmean, 5), "Cost": round(cost10, 2),
            "T_p50": round(p50, 2), "T_p90": round(p90, 2), "TTFT_p50": round(float(np.percentile(ttft, 50)), 2), "Time": round(time10, 2),
            "in_tok_p50": int(np.median(tin)) if tin else 0, "t_det_ms_p50": float(np.median([x.get("t_det_ms", 0) for x in pred])),
            "Total": round(total, 2), "by_cat": cat}

if __name__ == "__main__":
    rows = []
    for tag in sys.argv[1:]:
        for m in ("M1", "M2", "M3"):
            for s in ("dev", "holdout"):
                r = rubric(tag, m, s)
                if r: rows.append(r)
    keys = ["tag", "emb", "method", "set", "A", "B", "R", "U_unans", "false_abs", "J", "Perf", "usd_q", "Cost", "T_p50", "T_p90", "TTFT_p50", "in_tok_p50", "Time", "Total", "errors"]
    print(" | ".join(keys))
    for r in rows: print(" | ".join(str(r[k]) for k in keys))
    json.dump(rows, open(os.path.join(h_core.OUT, f"rubric_{'_'.join(sys.argv[1:])}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
