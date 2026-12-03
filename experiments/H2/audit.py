r"""H2 (bên B, debate 3): audit M2 r3 on DEV only (0 LLM calls; reads cached outputs).
(1) duplicated context: blocks whose flat text is contained in an earlier block; (2) verify2 relabel: node picked by
first-match over the whole tree vs node that overlaps the block the LLM actually cited.
Run: set PYTHONDONTWRITEBYTECODE=1 & ..\C\.venv\Scripts\python.exe audit.py
"""
import os, sys, json, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h_core as H, llm

CFG = {"EMB": "06b", "S1_HARD": 0.40, "S1_LOW": 0.57, "VERIFY": "v2", "PARSE": "v2", "QUOTE": "v2", "UNITS": "dense"}

def main():
    H.CFG.update(CFG); H.GP.P.update({"S1_HARD": 0.40, "S1_LOW": 0.57})
    qs = H.load_set("dev"); W = H.HWorld(); Q, _ = H.qembed([x["question"] for x in qs])
    tot = dup = 0; relabel = []; per = []
    for x in qs:
        c = H.contexts(W, "M2", x["question"], Q[x["question"]]); B = c["blocks"]
        flats = [H.T.flat(t) for _, t in B]; d = 0
        for i, f in enumerate(flats):
            if any(f and f in flats[j] for j in range(len(flats)) if j != i and (j < i or len(flats[j]) > len(f))): d += len(B[i][1])
        tot += sum(len(t) for _, t in B); dup += d; per.append((x["id"], d, sum(len(t) for _, t in B)))
        k = hashlib.sha1(("low\n" + H.gen_prompt(x["question"], B)).encode("utf-8")).hexdigest()
        if k not in llm._cache: continue
        js = llm.parse_json(llm._cache[k]["text"], True) or {}
        for cl in js.get("claims") or []:
            import re
            m = re.match(r"B?(\d+)", str(cl.get("block", "")))
            if not m or int(m.group(1)) >= len(B): continue
            r, t = B[int(m.group(1))]; sg = H.quote_segs(cl.get("quote", ""))
            if not sg or not H.in_order(sg, H.T.flat(t)): continue
            kk = H.E.norm_num(r["doc_number"])
            if kk not in W.trees: continue
            hits = [n for n in W.trees[kk]["nodes"] if n["kind"] in ("dieu", "appendix", "section", "prose", "footnote") and sg[0] in H.nflat(n)]
            if len(hits) > 1 and len({n["article"] for n in hits}) > 1:
                relabel.append((x["id"], r.get("article"), [n["article"] for n in hits], sg[0][:60]))
    print(json.dumps({"ctx_chars_total": tot, "dup_chars": dup, "dup_frac": round(dup / tot, 3),
                      "q_with_dup": sum(1 for _, d, _ in per if d), "n": len(per)}, ensure_ascii=False))
    for r in relabel: print("AMBIG-LABEL", r)

if __name__ == "__main__":
    main()
