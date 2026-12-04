r"""M3: bản Python chuẩn cho Worker + bộ kiểm.
Giống lượt 1 / lượt 2 của S-J60 với FTS5 (M2), thêm một khác biệt do Cloudflare: Vectorize trả tối đa 100 kết quả,
nên điểm theo văn bản chỉ tính trên TOPK chunk gần nhất (bản đã đo: 400).

  python experiments/M3/reference.py 100     # ghi out/vectors_100.json, out/qvec.json và in độ đủ ngữ cảnh
  python experiments/M3/reference.py 400
"""
import os, sys, io, json, glob, hashlib, shutil, time
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "M2"))
import fts_eval as M2

def main(topk):
    import numpy as np
    F, tmp = M2.load_code(); H, E, GP = F.H, F.E, F.GP
    for p in sorted(glob.glob(os.path.join(ROOT, "experiments", "**", "qemb_bge*.npz"), recursive=True)):
        with np.load(p) as z:
            for k in z.files: F._MEM.setdefault(k, z[k] / np.linalg.norm(z[k]))
    def offline(*a, **k): raise RuntimeError("thiếu vector câu hỏi trong cache")
    F.urllib.request.urlopen = offline; F.QCACHE = os.path.join(tmp, "none.npz")
    W = F.world(); K = F.CONFIGS["S-J60"]
    stexts = [n["lines"][0][:200] + "\n" + W.node_slices[id(n)][j] for _, n, j in W.slices]
    ctexts = [c["text"] for d in W.docs for c in d["chunks"]]
    W.idx = M2.FTS("merged", ctexts, [m["key"] for m in W.idx.meta], W.idx.meta)
    W.sidx = M2.FTS("merged", stexts, [k for k, _, _ in W.slices], W.sidx.meta)

    def rank(W, q, qv, hybrid, allow=None):  # chép h_core.rank (M2, UNITS=dense), chỉ đổi 400 -> topk
        sims = W.M @ qv
        if allow: sims = np.where(np.isin(W.chunk_doc, list(allow)), sims, -1.0)
        dn = [int(i) for i in np.argsort(-sims, kind="stable")[:100] if sims[i] > -1]
        docbest = {}
        for i in np.argsort(-sims, kind="stable")[:topk]:
            if sims[i] <= -1: break
            docbest.setdefault(W.chunk_doc[i], float(sims[i]))
        bm_docrank = {}
        for i, _ in W.idx.search(q, 100, allow): bm_docrank.setdefault(W.chunk_doc[i], len(bm_docrank))
        dd = {k: r for r, k in enumerate(sorted(docbest, key=lambda k: -docbest[k]))}
        fd = defaultdict(float)
        for d in (dd, bm_docrank):
            for k, r in d.items(): fd[k] += 1 / (60 + r)
        docorder = sorted(fd, key=lambda k: -fd[k])
        units, cbu = [], {}
        for i in dn:
            u = H.X.unit(W.idx.meta[i])
            if u not in cbu: units.append(u); cbu[u] = []
            cbu[u].append(i)
        return units, cbu, docbest, docorder, bm_docrank, (max(docbest.values()) if docbest else 0.0)
    H.rank = rank

    sha = lambda t: hashlib.sha1(t.encode("utf-8")).hexdigest()
    pack = lambda blocks: [[{k: v for k, v in r.items()}, sha(t), len(t)] for r, t in blocks]
    qvec, rows, stats = {}, [], defaultdict(int)
    def need(text): qvec[text] = F.qembed_bge([text])[text]
    for name in M2.SETS:
        for x in (json.loads(l) for l in io.open(os.path.join(ROOT, "data", "eval", name + ".jsonl"), encoding="utf-8") if l.strip()):
            q = x["question"]; need(q); qv = qvec[q]
            F.set_cfg(K["ret"], 0); c = F.ctx(W, q, qv); gate = GP.gate(W, q, c["sel"], c["s1"])
            segs = [H.T.flat(s) for s in M2.segments(x)]; ans = bool(x["expected_context_refs"]) and bool(segs)
            ok = lambda blocks: all(s in H.T.flat("\n".join(t for _, t in blocks)) for s in segs)
            rec = {"set": name, "id": x["id"], "question": q, "s1": c["s1"], "sel": list(c["sel"]), "gate": gate,
                   "blocks": pack(c["blocks"]), "blocks2": None,
                   "queries": H.subquestions(q) or [q]}
            stats["answerable"] += ans; stats["suff1"] += ans and ok(c["blocks"])
            try:
                b2, _ = F.p2_context(W, x, K, {q: qv}, 0)
                for s in H.subquestions(q): need(s)
                rec["blocks2"] = pack(b2); stats["with_pass2"] += ans; stats["suff2"] += ans and ok(b2)
            except RuntimeError: pass
            F.set_cfg(K["ret"], 0); rows.append(rec)
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    json.dump(rows, io.open(os.path.join(HERE, "out", f"vectors_{topk}.json"), "w", encoding="utf-8"), ensure_ascii=False)
    json.dump({t: [float(a) for a in v] for t, v in qvec.items()}, io.open(os.path.join(HERE, "out", "qvec.json"), "w", encoding="utf-8"), ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"topk={topk}", len(rows), "câu", dict(stats))

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    main(int(sys.argv[1]))
