"""M4: kết quả chuẩn của code Python đã đo, để so với bản TypeScript.
Đầu vào: out/blocks.json (worker/test/m4dump.ts). Trích dẫn "của LLM" được SINH GIẢ (cắt từ khối ngữ cảnh, kể cả ca sai)
vì chưa có câu trả lời thật cho prompt này; chỉ kiểm phần code tất định: prompt, verify v3, P2, jev_state, support_refs, parse_json.
Ghi out/expected.json.  Chạy: python experiments/M4/reference.py
"""
import os, sys, io, json, random, re
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "M2"))
import fts_eval as M2

def span(rng, t, lo=20, hi=200):
    if len(t) <= lo: return t
    a = rng.randrange(0, len(t) - lo); return t[a:a + rng.randrange(lo, hi)]

def claims(rng, blocks):
    out = []
    for _ in range(rng.randrange(0, 7)):
        i = rng.randrange(len(blocks)); t = blocks[i][1]; kind = rng.randrange(10)
        c = {"block": f"B{i}", "quote": span(rng, t)}
        if kind == 1: c["quote"] = span(rng, t[:len(t) // 2 + 1]) + " ... " + span(rng, t[len(t) // 2:])
        elif kind == 2: c["quote"] = c["quote"].upper()
        elif kind == 3: c["block"] = rng.choice([f"B{len(blocks) + 3}", "x", i, str(i)])
        elif kind == 4: c["quote"] = "không có câu này trong văn bản nào cả"
        elif kind == 5: c["quote"] = c["quote"].replace("\n", " "); c["clause"] = rng.choice(["Khoản 2", "khoản 2 Điều 3", ""])
        elif kind == 6:
            lines = [l for l in t.split("\n") if "‖" in l or " | " in l]
            if lines: c["quote"] = rng.choice(lines).replace("‖", "").strip()
        elif kind == 7: c["quote"] = "“" + span(rng, t) + "”; " + span(rng, t)
        elif kind == 8: c["quote"] = span(rng, t, 4, 12)
        elif kind == 9:
            lines = [l for l in t.split("\n") if re.match(r"\d+\.\s", l)]
            if lines: c["quote"] = rng.choice(lines)[:150]
        out.append(c)
    return out

def main():
    F, tmp = M2.load_code(); H, GP, E = F.H, F.GP, F.E
    W = F.world(); K = F.CONFIGS["S-J60"]; F.set_cfg(K["ret"])
    assert H.CFG["VERIFY"] == "v3" and H.CFG["QUOTE"] == "v2" and H.CFG["PROMPT"] == "v2" and not H.CFG.get("CHECKLIST") and not H.CFG.get("NONCE")
    H.PROMPT_V2 = H.PROMPT_V2.replace("tối đa 60 từ", "tối đa 500 từ")
    cases = json.load(io.open(os.path.join(HERE, "out", "blocks.json"), encoding="utf-8"))
    out = []
    for c in cases:
        rng = random.Random(c["key"])
        sup = GP.support_refs(W, c["sel"])
        rec = {"key": c["key"], "support": sup, "passes": []}
        for blocks in (c["blocks"], c["blocks2"]):
            if not blocks: continue
            blocks = [(dict(r), t) for r, t in blocks]
            js = {"answer": "x", "claims": claims(rng, blocks), "insufficient": rng.random() < 0.3}
            cites, bad = H.verify(js, blocks, W)
            rec["passes"].append({"prompt": H.gen_prompt(c["q"], blocks), "state": F.jev_state(c["q"], blocks), "js": js,
                                  "cites": cites, "bad": bad, "keep": F.keep({"js": js, "cites": cites}, "P2")})
        out.append(rec)
    raws = ['{"answer":"a","claims":[]}', 'Đây là JSON: ```json\n{"a":{"b":"}"}}\n``` xong', '{"a":1} thừa }', 'không có', '{"a":', '{"a":"\\"}"} {"b":2}', '']
    json.dump({"cases": out, "parse": [[r, F.llm.parse_json(r, True)] for r in raws]},
              io.open(os.path.join(HERE, "out", "expected.json"), "w", encoding="utf-8"), ensure_ascii=False)
    n = sum(len(p["cites"]) for x in out for p in x["passes"])
    print(len(out), "câu,", sum(len(x["passes"]) for x in out), "lượt,", n, "trích dẫn chuẩn")

if __name__ == "__main__": main()
