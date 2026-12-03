r"""Agent G round 1, exp G3: latency/cost of the deterministic path + lexical-only fallback quality.
  (a) SQLite FTS5 (same engine D1 uses) over chunk nodes: build time, per-doc incremental insert, DB size, query p50/p95,
      recall@5 (doc, Điều) on v2 + complex vs dense-1024 (C's cached corpus embeddings, truncated).  Local SQLite has no
      network hop; D1 adds a Worker->D1 round trip (not measured here).
  (b) Query-embedding latency, ONE question per request (unbatched, as in production), qwen3-embedding-8b via OpenRouter
      from this dev machine, n=12.  Cost logged.
Run: set PYTHONDONTWRITEBYTECODE=1 & C:\AI\LegalRAG\experiments\C\.venv\Scripts\python.exe C:\AI\LegalRAG\experiments\G\g3_latency.py
"""
import os, re, json, time, sqlite3
import numpy as np
import common as G, g1_context as X

def fts_query(q):
    w = [t for t in re.findall(r"\w+", q.lower()) if len(t) > 1]
    return " OR ".join(f'"{t}"' for t in dict.fromkeys(w))

def main():
    c = G.Corpus(); out = {}
    db = os.path.join(G.HERE, "g3_fts.sqlite")
    if os.path.exists(db): os.remove(db)
    con = sqlite3.connect(db)
    con.execute("create table nodes(id integer primary key, doc text, unit text, text text)")
    con.execute("create virtual table fts using fts5(text, content='nodes', content_rowid='id', tokenize=\"unicode61 remove_diacritics 0\")")
    t0 = time.perf_counter(); per_doc = []
    for k in c.by_doc:
        a = time.perf_counter()
        rows = [(i, k, "|".join(c.unit_of[i]), c.texts[i]) for i in c.by_doc[k]]
        con.executemany("insert into nodes values(?,?,?,?)", rows)
        con.executemany("insert into fts(rowid, text) values(?,?)", [(r[0], r[3]) for r in rows])
        con.commit(); per_doc.append(time.perf_counter() - a)
    out["fts_build_s"] = round(time.perf_counter() - t0, 2)
    out["per_doc_insert_ms_p50_max"] = [round(float(np.median(per_doc)) * 1000, 1), round(max(per_doc) * 1000, 1)]
    con.execute("vacuum"); out["db_mb"] = round(os.path.getsize(db) / 1e6, 1); out["n_nodes"] = len(c.texts)
    v2, cx = G.load(G.V2), G.load(G.CX)
    qs = v2 + [q for q in cx if q["expected_context_refs"]]
    Qall = np.vstack([G.qemb("v2", [q["question"] for q in v2]), G.qemb("cx", [q["question"] for q in cx])[[i for i, q in enumerate(cx) if q["expected_context_refs"]]]])
    Md = c.M[:, :1024]; Md = Md / np.linalg.norm(Md, axis=1, keepdims=True)
    lat, rec = [], {"fts5": [], "dense1024": [], "union_fts_dense": []}
    for q, qv in zip(qs, Qall):
        gu = X.gold_units(c, q)
        if not gu: continue
        a = time.perf_counter()
        hits = con.execute("select n.unit from fts join nodes n on n.id=fts.rowid where fts match ? order by bm25(fts) limit 40", (fts_query(q["question"]),)).fetchall()
        lat.append(time.perf_counter() - a)
        fu = list(dict.fromkeys(tuple(h[0].split("|", 1)) for h in hits))[:5]
        qv = qv[:1024] / np.linalg.norm(qv[:1024]); du = X.unit_rank(c, Md @ qv)[0][:5]
        uu = list(dict.fromkeys(du[:3] + fu[:2] + du[3:]))[:5]  # shortcut: naive 3+2 merge, no RRF tuning
        for nm, us in (("fts5", fu), ("dense1024", du), ("union_fts_dense", uu)):
            rec[nm].append(sum(u in us for u in gu) / len(gu))
    out["fts_query_ms_p50_p95"] = [round(float(np.percentile(lat, p)) * 1000, 2) for p in (50, 95)]
    out["recall@5_unit_(v2+complex answerable, n=%d)" % len(rec["fts5"])] = {k: round(float(np.mean(v)), 3) for k, v in rec.items()}
    # (b) unbatched query embedding latency
    el = []
    for q in cx[:12]:
        a = time.perf_counter(); G.embed([q["question"]]); el.append(time.perf_counter() - a)
    out["embed_single_s"] = {"n": len(el), "p50": round(float(np.median(el)), 2), "p95": round(float(np.percentile(el, 95)), 2), "max": round(max(el), 2)}
    out["embed_cost_usd_this_run"] = G.COST["embed"]
    json.dump(out, open(os.path.join(G.HERE, "g3_latency.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
