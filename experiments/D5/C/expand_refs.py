"""refs=expand applied post hoc to ANY run file (other sides' too): every retrieved ref with path 'toàn văn' is replaced by the Điều of
that document in the question's dense unit ranking (same rule as gen.py --refs expand). 0 LLM.
Usage: expand_refs.py <set> <in.jsonl> <out.jsonl>   (judge file copied next to out if present)"""
import os, sys, json, hashlib, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); H_DIR = r"C:\LegalRAG\experiments\H"
import importlib.util
_spec = importlib.util.spec_from_file_location("llm", os.path.join(HERE, "llm.py")); LLM = importlib.util.module_from_spec(_spec)
sys.modules["llm"] = LLM; _spec.loader.exec_module(LLM)
sys.path.insert(0, os.path.join(H_DIR, "vendor")); sys.path.insert(0, H_DIR)
import h_core as H
sys.path.insert(0, HERE); import common
FROZEN = json.load(open(os.path.join(H_DIR, "runs", "FROZEN_d4.json"), encoding="utf-8"))["configs"]["M2-A-final"]["cfg"]
H.CFG.update(FROZEN); H.GP.P.update({"S1_HARD": H.CFG["S1_HARD"], "S1_LOW": H.CFG["S1_LOW"]})
QC = dict(np.load(os.path.join(HERE, "qemb_bge_C.npz"))); key = lambda q: hashlib.sha1(q.encode("utf-8")).hexdigest()
def expand(W, x, refs, cache={}):
    if x["id"] not in cache:
        v = QC[key(x["question"])]; v = v / np.linalg.norm(v)
        cache[x["id"]] = H.rank(W, x["question"], v, True, H.found_docs(W, x["question"]) or None)[0]
    units = cache[x["id"]]; out = []
    for r in refs:
        if r.get("path") == "toàn văn":
            k = H.E.norm_num(r["doc_number"]); us = [H.GP.unit_ref(W, u) for u in units if u[0] == k]
            out += [dict(u, path="toàn văn") for u in us if u.get("article")] or [r]
        else: out.append(r)
    return [dict(t) for t in {json.dumps(z, sort_keys=True, ensure_ascii=False): z for z in out}.values()]
if __name__ == "__main__":
    s, fin, fout = sys.argv[1:4]
    W = H.HWorld(); M = np.load(r"C:\LegalRAG\data\index\bge-m3\vectors.npy"); W.M = M
    G = {x["id"]: x for x in common.load_set(s)}
    with open(fout, "w", encoding="utf-8") as f:
        for l in open(fin, encoding="utf-8"):
            r = json.loads(l); r["retrieved_refs"] = expand(W, G[r["id"]], r.get("retrieved_refs", [])); f.write(json.dumps(r, ensure_ascii=False) + "\n")
    j = fin.replace(".jsonl", ".judge_sol.json")
    if os.path.exists(j): shutil.copy(j, fout.replace(".jsonl", ".judge_sol.json"))
