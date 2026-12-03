r"""Analyse E2 (Jev choice over all Điều headings of the top doc): gold Điều rank, Jev vs dense; union policies."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
R = [json.loads(l) for l in open(os.path.join(HERE, "jev_e2.jsonl"), encoding="utf-8")]
akey = lambda a: "A" + "".join(c for c in a.replace("Điều", "").replace("đ", "d") if c.isascii() and c.isalnum())
def stats(rs, name):
    jr, dr = [], []
    for r in rs:
        pr = r["answers"]["dieu"]["probabilities"]; order = sorted(pr, key=lambda k: -pr[k])
        for g in r["gold"]:
            jr.append(order.index(g) if g in order else 999)
            d = r["urank"][f"{r['doc']}|Điều {g[1:]}"] if f"{r['doc']}|Điều {g[1:]}" in r["urank"] else None
            dr.append(999 if d is None else d)
    rec = lambda xs, k: sum(x < k for x in xs)
    print(f"{name}: {len(rs)} q, {len(jr)} gold Điều | recall@k k=1,2,3,5,10 Jev", [rec(jr, k) for k in (1, 2, 3, 5, 10)],
          "dense", [rec(dr, k) for k in (1, 2, 3, 5, 10)], "| dense top5 ∪ Jev top2:", sum(d < 5 or j < 2 for d, j in zip(dr, jr)),
          "dense top5 ∪ Jev top1:", sum(d < 5 or j < 1 for d, j in zip(dr, jr)), "dense top7:", rec(dr, 7))
    return jr, dr
S = set(json.load(open(os.path.join(HERE, "e2_eligible.json"))) and [e[0] for e in json.load(open(os.path.join(HERE, "e2_eligible.json"))) if not e[2]])
stats(R, "all sample"); stats([r for r in R if r["id"] in S], "ctx pass1 insufficient"); stats([r for r in R if r["id"] not in S], "ctx pass1 sufficient")
conf = [r["answers"]["dieu"].get("confidence") for r in R]; print("confidence p50", sorted(c for c in conf if c is not None)[len(conf) // 2])
for r in R:
    if r["id"] in S:
        pr = r["answers"]["dieu"]["probabilities"]; order = sorted(pr, key=lambda k: -pr[k])
        print(r["id"], "gold", r["gold"], "Jev top3", [(k, pr[k]) for k in order[:3]], "dense", r["urank"])
