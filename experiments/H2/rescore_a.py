r"""H2: re-verify bên A's cached DEV outputs (experiments\H, read-only) with H2's verify v3 (label from cited block, all quote
segments, case-insensitive). Tests the hypothesis: I2's short quotes (5-25 words) lose A because v2 labels a short quote with
the FIRST node of the tree that contains it. 0 LLM calls; nothing is written under experiments\H.
Run: ..\C\.venv\Scripts\python.exe rescore_a.py
"""
import os, sys, json, hashlib, re
HH = r"C:\LegalRAG\experiments\H"; sys.path.insert(0, os.path.join(HH, "vendor")); sys.path.insert(0, HH)
import h_core as Hc, llm  # bên A's modules (H)
sys.path.insert(0, r"C:\LegalRAG\scripts\eval"); import score as S
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "h_core.py"), encoding="utf-8").read()
exec(src[src.index("KINDS = ("): src.index("def verify2(")], Hc.__dict__)   # pick_node, orig_case, nlow from H2
exec(src[src.index("def verify2("): src.index("def verify(")], Hc.__dict__)  # H2 verify2 (v2 path == H's, + v3)

BASE = {"EMB": "06b", "S1_HARD": 0.40, "S1_LOW": 0.57, "PARSE": "v2", "QUOTE": "v2", "UNITS": "dense"}
I1 = {"TOPN": 1, "PICK_SL": 2, "HEADER_CAP": 800, "SPECIAL_CAP": 1500, "SLICE_CAP": 1500, "SL_NB": 0}
RUNS = {"e06r3": {}, "e06d3a": {**I1, "PROMPT": "v1"}, "e06d3c": {**I1, "PROMPT": "v3"}, "e06d3b": {**I1, "PROMPT": "v2"}}

def main():
    Hc.GP.P.update({"S1_HARD": 0.40, "S1_LOW": 0.57}); Hc.CFG.update(BASE)  # EMB=06b must be set before HWorld/qembed
    qs = Hc.load_set("dev"); W = Hc.HWorld(); Q, _ = Hc.qembed([x["question"] for x in qs])
    for tag, cfg in RUNS.items():
        P = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(HH, "runs", f"{tag}_M2_dev.jsonl"), encoding="utf-8")}
        res = {}
        for ver in ("v2", "v3"):
            Hc.CFG.update({**BASE, **cfg, "VERIFY": ver}); A = []; B = []; miss = 0
            for x in qs:
                g = x["expected_context_refs"]
                if not g: continue
                p = P[x["id"]]
                if p["abstain"] and not p.get("answer"): A.append(0); B.append(0); continue  # gate abstention: unchanged
                blocks = Hc.contexts(W, "M2", x["question"], Q[x["question"]])["blocks"]
                k = hashlib.sha1(("low\n" + Hc.gen_prompt(x["question"], blocks)).encode("utf-8")).hexdigest()
                if k not in llm._cache: miss += 1; A.append(0); B.append(0); continue
                js = llm.parse_json(llm._cache[k]["text"], True) or {}
                cites, _ = Hc.verify2(W, js, blocks)
                if js.get("insufficient") or not cites: cites = []
                s = S.score_item(g, cites, [], (10,)); A.append(s["cite_doc_art_cov"]); B.append(s["cite_doc_art_cl_cov"])
            res[ver] = (round(sum(A) / len(A), 3), round(sum(B) / len(B), 3), miss)
        print(tag, "A/B/cache-miss  v2:", res["v2"], " v3:", res["v3"])

if __name__ == "__main__":
    main()
