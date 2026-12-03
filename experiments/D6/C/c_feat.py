r"""C round 1 (0-LLM): free signals for "K1 shown answer is weak (J<2)" and their AUC, split calibrate (dev4+h3) / check (h4+h5).
Population: answerable, K1 answered, no pass 2 (the answer a Jev check would send to pass 2). -> runs/items.json (Jev inputs)"""
import os, json, re
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); RUNS = os.path.join(HERE, "runs")
import sys; sys.path.insert(0, r"C:\LegalRAG\experiments\H")
MISS = re.compile(r"không (nêu|quy định|có thông tin|đề cập|thấy)|ngữ cảnh|chưa (nêu|có|đủ)|không đủ", re.I)
ASK = re.compile(r"\b(bao lâu|bao nhiêu|mấy|ai|khi nào|lúc nào|nào|gì|ở đâu|thế nào|ra sao|có phải|hay không|được không)\b|(?:không|chưa)\s*$", re.I)
def nsub(q):  # same split as h_core.subquestions (copied: no h_core import needed)
    out, ctx = [], ""
    for seg in re.split(r"\?|;|,|\s+và\s+|:", q):
        seg = seg.strip(" .")
        if not seg: continue
        if ASK.search(seg): out.append(seg); ctx = ""
        else: ctx += seg
    return len(out)

def auc(y, s):
    y, s = np.asarray(y, bool), np.asarray(s, float); p, n = s[y], s[~y]
    if not len(p) or not len(n): return float("nan")
    return float(((p[:, None] > n[None]).sum() + 0.5 * (p[:, None] == n[None]).sum()) / (len(p) * len(n)))

def items():
    L = {(l["set"], l["n"], l["id"]): l for l in json.load(open(os.path.join(RUNS, "labels.json"), encoding="utf-8"))}; out = []
    for s in ("dev4", "holdout3", "holdout4", "holdout5"):
        d = json.load(open(os.path.join(RUNS, f"dump_{s}.json"), encoding="utf-8"))
        for n in (0, 1):
            for i, v in d["runs"][f"K1_s{n}"].items():
                l = L[(s, n, i)]; r = v["rec"]; q = d["q"][i]["question"]
                if not v["gens"]: continue  # pre-LLM gate abstain
                g = v["gens"][-1] if r["pass2"] and len(v["gens"]) > 1 and r["answer"] == v["gens"][-1]["js"].get("answer", "") else v["gens"][0]
                quotes = [c.get("quote", "") for c in g["js"].get("claims") or []]
                out.append({**l, "q": q, "answer": r["answer"], "quotes": quotes, "ctx_chars": sum(len(t) for _, t in v["gens"][0]["blocks"]),
                            "f_qlen": len(q), "f_nsub": nsub(q), "f_ncite": len(r["cited_refs"]), "f_bad": r.get("bad_claims", 0),
                            "f_miss": int(bool(MISS.search(r["answer"]))), "f_alen": len(r["answer"]), "f_s1": -r["s1"]})
    return out

if __name__ == "__main__":
    X = items(); json.dump(X, open(os.path.join(RUNS, "items.json"), "w", encoding="utf-8"), ensure_ascii=False)
    pop = lambda sel: [x for x in X if x["set"] in sel and x["ans"] and not x["abstain"] and not x["pass2"]]
    for name, sel in (("cal dev4+h3", ("dev4", "holdout3")), ("chk h4+h5", ("holdout4", "holdout5"))):
        P = pop(sel); y = [x["J"] < 2 for x in P]
        print(name, "n", len(P), "pos(J<2)", sum(y), {f: round(auc(y, [x[f] for x in P]), 3) for f in ("f_qlen", "f_nsub", "f_ncite", "f_bad", "f_miss", "f_alen", "f_s1")},
              "f_ncite neg:", round(auc(y, [-x["f_ncite"] for x in P]), 3))
    print("chars state (q+answer+quotes) median", np.median([len(x["q"]) + len(x["answer"]) + sum(map(len, x["quotes"])) for x in X]))
