r"""Round 2, unified protocol (BRIEF "Vòng 2"): base vs cand retrieval, each scored under policy strict (M2-A-final) and
partial (C's P: abstain only when no claim verifies), retrieved_refs reported with C's refs=expand (gen.py logic, also the
old 'block' form for reference). LLM luna only where the prompt changed (unchanged prompt = same cached text); judge sol once,
fixed batches of 6 in gold order, only for the questions where any of the 4 configs differ; an answer identical to the base
answer of the same question reuses base's judge score (so identical outputs give d = 0 exactly). <= 3 codex threads.
Usage: run2.py <set> <tag> <cand cfg json file> [--samples 0,1]   -> runs/r2_<tag>_<set>_s<k>.json (one file per sample, resumable)"""
import os, sys, json, argparse, time
import numpy as np
from concurrent.futures import ThreadPoolExecutor
import a_core as A
import run_llm as R
H, GP, llm = A.H, A.GP, A.llm

def refs(W, c_units, blocks, mode):
    if mode == "block": return [r for r, _ in blocks]
    out = []  # C's gen.py --refs expand: a 'toàn văn' block -> the Điều of that doc, dense rank order
    for r, _ in blocks:
        if r.get("path") == "toàn văn":
            k = A.E.norm_num(r["doc_number"]); us = [GP.unit_ref(W, u) for u in c_units if u[0] == k]
            out += [dict(u, path="toàn văn") for u in us if u.get("article")] or [r]
        else: out.append(r)
    return [dict(t) for t in {json.dumps(x, sort_keys=True, ensure_ascii=False): x for x in out}.values()]

def build(W, qs, Q, cfg, nonce):
    A.set_cfg(cfg, nonce); out = {}
    for x in qs:
        q = x["question"]; c = A.contexts(W, q, Q[q]); blocks = c["blocks"]; reason = GP.gate(W, q, c["sel"], c["s1"])
        out[x["id"]] = {"blocks": blocks, "reason": reason, "prompt": None if reason else H.gen_prompt(q, blocks), "t_det_ms": round(c["t_det"] * 1000, 1),
                        "refs_x": refs(W, c["units"], blocks, "expand"), "refs_b": refs(W, c["units"], blocks, "block")}
    return out

def gen(W, b):
    if b["reason"]: return {"abstain_gate": True}
    txt, sec, _ = llm.call(b["prompt"], effort="low")
    js = llm.parse_json(txt, True) or {"answer": txt, "claims": [], "insufficient": False}
    cites, bad = H.verify(js, b["blocks"], W)
    return {"abstain_gate": False, "answer": js.get("answer", ""), "cites": cites, "insufficient": bool(js.get("insufficient")),
            "in_chars": len(b["prompt"]), "out_chars": len(txt)}

def rec(g, b, policy, refmode):
    r = {"retrieved_refs": b["refs_x" if refmode == "expand" else "refs_b"], "answer": "", "cited_refs": [], "abstain": True}
    if g["abstain_gate"]: return r
    ab = (g["insufficient"] and policy == "strict") or not g["cites"]
    r.update({"answer": g["answer"], "cited_refs": [] if ab else g["cites"], "abstain": ab}); return r

def judge_batches(G, items, ex):
    """items: [(id, answer)] in gold order, unique ids -> {id: score}"""
    batches = [items[j:j + 6] for j in range(0, len(items), 6)]
    def one(b):
        txt_items = "\n\n".join(f"### id={i}\nCÂU HỎI: {G[i]['question']}\nĐÁP ÁN CHUẨN: {G[i]['ground_truth']}\nCÂU TRẢ LỜI HỆ THỐNG: {a}" for i, a in b)
        got = {}
        for attempt in range(2):
            txt, _, _ = llm.call(R.HJ.PROMPT + "\n" + txt_items + ("\n" * attempt), model="gpt-6.1-sol")
            js = llm.parse_json(txt) or {}
            got = {str(s.get("id")): int(s.get("score", 0)) for s in js.get("scores", []) if str(s.get("score", "")).isdigit() or isinstance(s.get("score"), int)}
            if all(i in got for i, _ in b): break
        return got
    J = {}
    for got in ex.map(one, batches): J.update({k: max(0, min(2, v)) for k, v in got.items()})
    return J

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("set"); ap.add_argument("tag"); ap.add_argument("cfg"); ap.add_argument("--samples", default="0,1")
    a = ap.parse_args(); cfg = json.load(open(a.cfg, encoding="utf-8")); cfg.pop("POLICY", None)
    W = A.world(); qs = H.load_set(a.set); G = {x["id"]: x for x in qs}; Q = A.qembed_bge([x["question"] for x in qs])
    ex = ThreadPoolExecutor(3)
    for s in map(int, a.samples.split(",")):
        outp = os.path.join(A.A_DIR, "runs", f"r2_{a.tag}_{a.set}_s{s}.json")
        if os.path.exists(outp): print("exists", outp); continue
        t0 = time.time(); Bb, Bc = build(W, qs, Q, {}, s), build(W, qs, Q, cfg, s)
        gb = dict(zip(G, ex.map(lambda i: gen(W, Bb[i]), G))); gc = dict(zip(G, ex.map(lambda i: gen(W, Bc[i]), G)))
        conf = {}
        for name, gg, BB, pol in (("base", gb, Bb, "strict"), ("baseP", gb, Bb, "partial"), ("cand", gc, Bc, "strict"), ("candP", gc, Bc, "partial")):
            conf[name] = {i: rec(gg[i], BB[i], pol, "expand") for i in G}
            conf[name + "_blockrefs"] = {i: rec(gg[i], BB[i], pol, "block") for i in G}
        sig = lambda r: json.dumps([r["answer"], r["abstain"], r["cited_refs"], r["retrieved_refs"]], sort_keys=True, ensure_ascii=False)
        D = [i for i in G if len({sig(conf[n][i]) for n in ("base", "baseP", "cand", "candP")}) > 1]
        need = lambda n: [(i, conf[n][i]["answer"]) for i in D if G[i]["expected_context_refs"] and not conf[n][i]["abstain"] and conf[n][i]["answer"]]
        jb_items = {i: ans for i, ans in need("base") + need("baseP")}  # base & baseP share the generation: same answer per id
        Jb = judge_batches(G, list(jb_items.items()), ex)
        jc_items = {i: ans for i, ans in need("cand") + need("candP") if jb_items.get(i) != ans}
        Jc = judge_batches(G, list(jc_items.items()), ex)
        Jc_full = {i: (Jb[i] if jb_items.get(i) == conf["candP"][i]["answer"] and i in Jb else Jc.get(i, 0)) for i in D}
        per = {}
        for n in conf:
            J = Jb if n.startswith("base") else Jc_full
            per[n] = {i: R.perq(G[i], conf[n][i], J)[1] for i in D}
        res = {"set": a.set, "tag": a.tag, "cfg": cfg, "sample": s, "D": D, "kind": {i: ("a" if G[i]["expected_context_refs"] else "u") for i in G},
               "per": per, "Jb": Jb, "Jc": Jc_full, "n_judge_calls": [(len(jb_items) + 5) // 6, (len(jc_items) + 5) // 6],
               "tok": {i: [len(Bb[i]["prompt"] or "") / 3, len(Bc[i]["prompt"] or "") / 3] for i in G},
               "out": {i: [gb[i].get("out_chars", 0) / 3, gc[i].get("out_chars", 0) / 3] for i in G},
               "gate": {i: [bool(Bb[i]["reason"]), bool(Bc[i]["reason"])] for i in G},
               "t_det": {i: [Bb[i]["t_det_ms"], Bc[i]["t_det_ms"]] for i in G},
               "insuff": {i: [gb[i].get("insufficient"), gc[i].get("insufficient")] for i in G},
               "min": round((time.time() - t0) / 60, 1)}
        json.dump(res, open(outp, "w", encoding="utf-8"), ensure_ascii=False)
        print(f"sample {s}: D={len(D)} judge calls {res['n_judge_calls']} {res['min']} min", flush=True)

if __name__ == "__main__":
    main()
