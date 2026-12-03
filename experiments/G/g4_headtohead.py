r"""Agent G round 2, exp G4 (0 LLM): F's P0..P5/WK (imported read-only from experiments/F, no bytecode written) vs G's
G_union on EXACTLY the same questions (whole complex = dev per orchestrator, + v2), same query embeddings
(qwen3-embedding-8b), at 4096 and 1024 dims, scored with BOTH matchers (F's tree.flat and G's norm).
Also: marginal gain + token cost of each P-step (ablation), and assembly time.
Run: set PYTHONDONTWRITEBYTECODE=1 & C:\AI\LegalRAG\experiments\C\.venv\Scripts\python.exe C:\AI\LegalRAG\experiments\G\g4_headtohead.py
"""
import os, sys, json, time
import numpy as np
import common as G, g1_context as X, g1b_union as U
import importlib.util
def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m; spec.loader.exec_module(m); return m
FD = r"C:\AI\LegalRAG\experiments\F"
sys.path.insert(0, os.path.join(FD, "c_copy"))
_mine = sys.modules["common"]
_load("common", os.path.join(FD, "common.py")); T = _load("tree", os.path.join(FD, "tree.py"))
F2 = _load("exp_f2_context", os.path.join(FD, "exp_f2_context.py"))  # F's `from common import` resolved to F's common
sys.modules["common"] = _mine

def main():
    c = G.Corpus(); L = X.Lines(c); W = F2.World()
    assert len(W.M) == len(c.M)
    v2, cx = G.load(G.V2), G.load(G.CX)
    qs = [q for q in cx + v2 if q["expected_context_refs"]]
    Qmine = dict(zip([q["id"] for q in v2], G.qemb("v2", [q["question"] for q in v2])))
    Qmine.update(zip([q["id"] for q in cx], G.qemb("cx", [q["question"] for q in cx])))
    M4 = W.M.copy(); out = {}
    for dims in (4096, 1024):
        Md = M4[:, :dims] / np.linalg.norm(M4[:, :dims], axis=1, keepdims=True)
        W.M = Md; cM = c.M; c.M = Md
        rows = []
        for q in qs:
            qv = Qmine[q["id"]][:dims]; qv = qv / np.linalg.norm(qv)
            t0 = time.perf_counter(); ctxF, info = F2.contexts(W, q["question"], qv, F2.DEFAULT); tF = time.perf_counter() - t0
            allow = ({G.norm_num(m.group(0)) for m in G.NUM_RE.finditer(q["question"])} & c.keyset) or None
            t0 = time.perf_counter(); u, cb, ds = X.unit_rank(c, Md @ qv, allow); gctx, _ = U.g_union(c, L, q["question"], u, cb, ds)
            tG = time.perf_counter() - t0
            ctxs = {k: ctxF[k] for k in ("P0", "P1", "P2", "P3", "P4", "P5", "WK")}; ctxs["G_union"] = gctx
            segs = [s for s in q["source_excerpt"].split(" | ") if s.strip()]
            r = {"id": q["id"], "set": "cx" if q["id"].startswith("cx") else "v2", "cat": q["category"], "msF": tF * 1000, "msG": tG * 1000}
            for k, t in ctxs.items():
                fl, nm = T.flat(t), G.norm(t)
                r[k] = {"flat": all(T.flat(s) in fl for s in segs), "norm": all(G.norm(s) in nm for s in segs), "tok": len(t) / 3}
            rows.append(r)
        c.M = cM
        res = {}
        for st in ("cx", "v2"):
            R = [r for r in rows if r["set"] == st]
            res[st] = {k: {"all_in_flat": f'{sum(r[k]["flat"] for r in R)}/{len(R)}', "all_in_norm": f'{sum(r[k]["norm"] for r in R)}/{len(R)}',
                           "tok_mean": int(np.mean([r[k]["tok"] for r in R])), "tok_p90": int(np.percentile([r[k]["tok"] for r in R], 90))}
                       for k in ("P0", "P1", "P2", "P3", "P4", "P5", "WK", "G_union")}
            res[st]["fails_flat"] = {k: [r["id"] for r in R if not r[k]["flat"]] for k in ("P0", "P5", "WK", "G_union")}
        res["assemble_ms_p50_F_all_policies"] = round(float(np.median([r["msF"] for r in rows])), 1)
        res["assemble_ms_p50_G_union"] = round(float(np.median([r["msG"] for r in rows])), 1)
        out[dims] = res
    json.dump(out, open(os.path.join(G.HERE, "g4_headtohead.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
