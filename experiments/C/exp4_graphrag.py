r"""Round-2 experiment (Agent C): mini GraphRAG (LightRAG/MS-GraphRAG style) on 10 v2 documents.
1) LLM entity/relation extraction per document (nemotron-3.5-lightning:free), measure tokens + time.
2) Local-search retrieval: question -> top entities (embedding) -> +1-hop -> Điều provenance -> ranked units.
   Compare recall with C's dense+router restricted to the same 10 docs and over the full corpus.
3) Incremental: Louvain communities before/after adding each document -> how many community summaries to redo.
Run: C:\AI\LegalRAG\experiments\C\.venv\Scripts\python.exe C:\AI\LegalRAG\experiments\C\exp4_graphrag.py
"""
import os, sys, re, json, time, glob
import numpy as np, networkx as nx
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exp1_bm25 as E
import exp2_hybrid as H
import exp3_v2 as X
sys.path.insert(0, r"C:\AI\LegalRAG\scripts\eval")
import score as S

HERE = os.path.dirname(os.path.abspath(__file__))
EXTRACT_MODEL = "nvidia/nemotron-3-ultra-550b-a55b:free"  # lightning:free looped: 20k reasoning tokens, 0 output (1st try, logged)
SUBSET = ["427/QĐ-TTg", "426/QĐ-TTg", "972/QĐ-UBND", "1314/QĐ-UBND", "423/QĐ-BVHTTDL", "39/2026/QĐ-UBND",
          "17/2026/TT-BQP", "16/2026/TT-BTC", "19/2026/TT-BTC", "76/2026/NĐ-CP"]
CACHE = os.path.join(HERE, "exp4_extract_cache.json")
PROMPT = """Bạn là hệ thống trích xuất đồ thị tri thức (GraphRAG) cho văn bản pháp luật Việt Nam.
Đọc văn bản dưới đây, liệt kê MỌI thực thể quan trọng (cơ quan, chức danh, chủ thể, văn bản pháp luật, khái niệm pháp lý,
quỹ/tổ chức, mức tiền/thời hạn, địa danh, hành vi) và MỌI quan hệ giữa chúng. Mỗi dòng một mục, đúng định dạng, không giải thích:
E|<tên thực thể>|<loại>|<Điều chứa thông tin, vd "Điều 3" hoặc rỗng>|<mô tả ngắn 1 câu>
R|<thực thể nguồn>|<thực thể đích>|<mô tả quan hệ ngắn>|<Điều chứa thông tin>
Số hiệu văn bản: {so_hieu}
--- VĂN BẢN ---
{text}"""

def llm(prompt):
    t = time.perf_counter()
    for attempt in range(6):
        try:
            r = H.post("chat/completions", {"model": EXTRACT_MODEL, "messages": [{"role": "user", "content": prompt}],
                                            "temperature": 0, "max_tokens": 20000, "reasoning": {"effort": "low"}})
            if "choices" in r: return r["choices"][0]["message"]["content"] or "", r.get("usage", {}), time.perf_counter() - t
            raise RuntimeError(str(r)[:300])
        except Exception as e:
            print("retry", attempt, str(e)[:200], flush=True); time.sleep(20 * (attempt + 1))
    raise RuntimeError("extract failed")

def nname(s): return re.sub(r"\s+", " ", s.strip().lower())

def parse_lines(txt, key):
    ents, rels = [], []
    for l in txt.splitlines():
        p = [x.strip() for x in l.strip().strip("`").split("|")]
        if p[0] == "E" and len(p) >= 4: ents.append({"name": p[1], "type": p[2], "dieu": E_dieu(p[3]), "desc": p[4] if len(p) > 4 else "", "doc": key})
        if p[0] == "R" and len(p) >= 4: rels.append({"src": p[1], "dst": p[2], "desc": p[3], "dieu": E_dieu(p[4] if len(p) > 4 else ""), "doc": key})
    return ents, rels

def E_dieu(s):
    m = re.search(r"Điều\s+(\d+[a-zđ]?)", s or ""); return f"Điều {m.group(1)}" if m else ""

def build_graph(ext, keys):
    G = nx.Graph()
    for k in keys:
        for e in ext[k]["ents"]:
            n = nname(e["name"]); G.add_node(n)
            G.nodes[n].setdefault("prov", set()).add((k, e["dieu"])); G.nodes[n].setdefault("desc", e["desc"])
        for r in ext[k]["rels"]:
            a, b = nname(r["src"]), nname(r["dst"])
            for n in (a, b):
                if n not in G: G.add_node(n, prov=set(), desc="")
            G.add_edge(a, b); G.edges[a, b].setdefault("prov", set()).add((k, r["dieu"]))
    return G

def communities(G):
    return [frozenset(c) for c in nx.community.louvain_communities(G, seed=0)] if G.number_of_nodes() else []

def main():
    docs = {d["key"]: d for d in (E.parse_doc(os.path.basename(f), E.extract(f)) for f in sorted(glob.glob(E.RAW + r"\*.docx")))}
    raw = {E.norm_num(d["so_hieu"]): E.extract(os.path.join(E.RAW, d["file"])) for d in docs.values()}
    keys = [E.norm_num(s) for s in SUBSET]
    ext = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
    for k in keys:
        if k in ext: continue
        txt, usage, sec = llm(PROMPT.format(so_hieu=docs[k]["so_hieu"], text=raw[k]))
        ents, rels = parse_lines(txt, k)
        ext[k] = {"chars": len(raw[k]), "sec": round(sec, 1), "usage": usage, "ents": ents, "rels": rels, "raw": txt}
        print(k, ext[k]["chars"], ext[k]["sec"], usage.get("prompt_tokens"), usage.get("completion_tokens"), len(ents), len(rels), flush=True)
        json.dump(ext, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False)
        assert ents, "0 entities parsed: stop to save shared free quota"
    # --- indexing cost
    ptok = sum(ext[k]["usage"].get("prompt_tokens", 0) for k in keys); ctok = sum(ext[k]["usage"].get("completion_tokens", 0) for k in keys)
    rtok = sum((ext[k]["usage"].get("completion_tokens_details") or {}).get("reasoning_tokens", 0) or 0 for k in keys)
    secs = [ext[k]["sec"] for k in keys]
    price = {"gemini-3.1-flash-lite": (0.25e-6, 1.5e-6), "deepseek-v4-flash": (0.09e-6, 0.18e-6)}
    cost = {m: round(ptok * a + ctok * b, 4) for m, (a, b) in price.items()}
    # --- incremental: add docs one by one, count communities that changed (each = 1 LLM summary call in MS GraphRAG)
    inc = []; prev = set()
    for i in range(1, len(keys) + 1):
        G = build_graph(ext, keys[:i]); C = set(communities(G))
        inc.append({"after_doc": keys[i - 1], "nodes": G.number_of_nodes(), "edges": G.number_of_edges(), "communities": len(C),
                    "communities_new_or_changed": len(C - prev)}); prev = C
    G = build_graph(ext, keys)
    names = list(G.nodes)
    # merged entities across docs (same normalised name from >=2 docs) -> entity resolution needed on insert
    cross = sum(1 for n in names if len({p[0] for p in G.nodes[n]["prov"]}) >= 2)
    # --- retrieval: local search
    ent_txt = [f"{n}: {G.nodes[n].get('desc', '')}"[:300] for n in names]
    EV = np.vstack([H.embed(ent_txt[i:i + 128]) for i in range(0, len(ent_txt), 128)])
    gold = [json.loads(l) for l in open(X.V2, encoding="utf-8")]
    gold = [g for g in gold if E.norm_num(g["expected_context_refs"][0]["doc_number"]) in keys]
    QV = H.embed([g["question"] for g in gold])
    _, idx, texts, M = X.build(); allkeys = set(docs)
    preds = {"graphrag_local": [], "C_denseR_subset": [], "C_denseR_full": []}
    for g, qv in zip(gold, QV):
        sims = EV @ qv; top = np.argsort(-sims)[:10]; score = {}
        for j in top:
            n = names[j]; w = float(sims[j])
            for (k, d) in G.nodes[n]["prov"]: score[(k, d)] = score.get((k, d), 0) + w
            for nb in G.neighbors(n):
                for (k, d) in G.edges[n, nb]["prov"]: score[(k, d)] = score.get((k, d), 0) + 0.5 * w
        ranked = sorted(score, key=lambda u: -score[u])
        preds["graphrag_local"].append({"id": g["id"], "cited_refs": [], "retrieved_refs": [{"doc_number": docs[k]["so_hieu"], "article": d} for k, d in ranked[:10]]})
        for name, allow in (("C_denseR_subset", set(keys)), ("C_denseR_full", allkeys)):
            sims2 = np.where(np.array([m["key"] in allow for m in idx.meta]), M @ qv, -1)
            found = {E.norm_num(m.group(0)) for m in E.NUM_RE.finditer(g["question"])} & allkeys
            if found: sims2 = np.where(np.array([m["key"] in found for m in idx.meta]), sims2, -1)
            units = list(dict.fromkeys(X.unit(idx.meta[int(i)]) for i in np.argsort(-sims2)[:50]))
            preds[name].append({"id": g["id"], "cited_refs": [], "retrieved_refs": [X.ref(idx, u, docs) for u in units[:10]]})
    res = {}
    for name, p in preds.items():
        r, _ = S.score(gold, p); res[name] = {c: {m: round(v, 3) for m, v in r[c].items() if m.startswith("recall") or m == "n"} for c in r}
        with open(os.path.join(HERE, f"exp4_pred_{name}.jsonl"), "w", encoding="utf-8") as f:
            for x in p: f.write(json.dumps(x, ensure_ascii=False) + "\n")
    # per-question: where does graph beat C (doc+art recall@5)?
    better = []
    for a, b in zip(preds["graphrag_local"], preds["C_denseR_full"]):
        ga = S.score_item(next(g for g in gold if g["id"] == a["id"])["expected_context_refs"], [], a["retrieved_refs"], (5,))["recall@5_doc_art"]
        cb = S.score_item(next(g for g in gold if g["id"] == a["id"])["expected_context_refs"], [], b["retrieved_refs"], (5,))["recall@5_doc_art"]
        if ga != cb: better.append((a["id"], "graph" if ga > cb else "C", ga, cb))
    out = {"n_docs": len(keys), "index": {"prompt_tokens": ptok, "completion_tokens": ctok, "reasoning_tokens": rtok,
           "sec_per_doc_p50": float(np.median(secs)), "sec_per_doc_max": max(secs), "sec_total": round(sum(secs), 1),
           "chars_total": sum(ext[k]["chars"] for k in keys), "entities": sum(len(ext[k]["ents"]) for k in keys),
           "relations": sum(len(ext[k]["rels"]) for k in keys), "graph_nodes": G.number_of_nodes(), "graph_edges": G.number_of_edges(),
           "cross_doc_entities": cross, "paid_cost_estimate_usd": cost,
           "ents_without_dieu": sum(1 for k in keys for e in ext[k]["ents"] if not e["dieu"])},
           "incremental": inc, "retrieval": res, "per_q_diff_recall@5_doc_art": better, "embed_cost_usd": H.COST["embed"]}
    json.dump(out, open(os.path.join(HERE, "exp4_results.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
