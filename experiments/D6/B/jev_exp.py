r"""D6/B round 1: Jev as a retrieval chooser, measured against gold refs (0 LLM besides Jev).
E1 doc : multi_doc q, fused top-6 docs as cards (số hiệu + title), one noul per card "needed to answer?".
E2 dieu: top selected doc with >= 8 Điều, ALL its Điều headings as `choice` criteria; probabilities = Jev ranking.
  python jev_exp.py e1|e2 [--n N] [--ids a,b] [--dry]      results appended to jev_e1.jsonl / jev_e2.jsonl"""
import os, sys, json, argparse, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "k1"))
sys.path.insert(0, r"C:\LegalRAG\experiments\D6\common")
from jev import Jev
J = Jev(cache=os.path.join(HERE, "jev_cache.json"), ledger=os.path.join(HERE, "jev_ledger.jsonl"), cap_usd=0.015)
NCAND = 6

def card(W, k): return W.dk[k]["head"][:160]

def e1_req(W, r):
    cands = r["docorder10"][:NCAND]
    state = "CÂU HỎI: " + r["q"] + "\nVĂN BẢN ỨNG VIÊN:\n" + "\n".join(f"[D{i}] {card(W, k)}" for i, k in enumerate(cands))
    state += "\nVới mỗi [D#]: văn bản đó có chứa quy định cần dùng để trả lời câu hỏi (toàn bộ hoặc một vế) không?"
    qs = {f"d{i}": {"type": "noul", "instructions": f"[D{i}] cần để trả lời"} for i in range(len(cands))}
    return cands, state, qs

def akey(a): return "A" + re.sub(r"[^0-9A-Za-z]", "", a.replace("Điều", "").replace("đ", "d"))

def e2_req(W, r, k):
    ns = W.dorder[k]; crit = {}
    for n in ns:
        kk = akey(n["article"])
        if kk not in crit: crit[kk] = re.sub(r"\[\d+\]", "", n["lines"][0])[:110]  # drop VBHN footnote marks
    state = "CÂU HỎI: " + r["q"] + "\nVĂN BẢN: " + card(W, k)
    qs = {"dieu": {"type": "choice", "instructions": "Điều nào của văn bản này chứa quy định trả lời trực tiếp câu hỏi?", "criteria": crit}}
    return state, qs

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("exp"); ap.add_argument("--n", type=int, default=0); ap.add_argument("--ids", default="")
    ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
    import final_core as F
    W = F.world(); E = F.E
    rows = json.load(open(os.path.join(HERE, "diag_dev6.json"), encoding="utf-8"))
    ids = a.ids.split(",") if a.ids else None
    out = open(os.path.join(HERE, f"jev_{a.exp}.jsonl"), "a", encoding="utf-8")
    done = 0
    for r in rows:
        if ids and r["id"] not in ids: continue
        if a.n and done >= a.n: break
        if a.exp == "e1":
            if not ids and r["cat"] != "multi_doc": continue
            cands, state, qs = e1_req(W, r); rec = {"id": r["id"], "cands": cands, "gold": r["gdocs"], "sel": r["sel"]}
        else:
            k = r["sel"][0] if r["sel"] else None
            if not r["answerable"] or k is None or len(W.dorder[k]) < 8: continue
            gold = [a_ for kk, a_ in (x.split("|") for x in r["gart_unitrank"]) if kk == k and a_]
            if not ids and not gold: continue
            state, qs = e2_req(W, r, k); rec = {"id": r["id"], "doc": k, "gold": [akey(g) for g in gold], "urank": r["gart_unitrank"]}
        body_chars = len(state) + len(json.dumps(qs, ensure_ascii=False))
        if a.dry:
            print(r["id"], body_chars, "chars"); print(state[:600]); print(json.dumps(qs, ensure_ascii=False)[:600]); done += 1; continue
        res = J.decide(state, qs)
        rec.update({"answers": res.get("answers"), "usage": res.get("usage"), "lat": res.get("_latency_s"), "cached": res["_cached"], "chars": body_chars})
        out.write(json.dumps(rec, ensure_ascii=False) + "\n"); out.flush(); done += 1
        print(r["id"], "lat", res.get("_latency_s"), "usage", res.get("usage"), "spent", round(J.spent, 6), flush=True)

if __name__ == "__main__":
    main()
