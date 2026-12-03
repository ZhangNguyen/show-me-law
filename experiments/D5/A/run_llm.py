r"""Paired LLM check, only on questions whose context differs between base and candidate (identical prompt => identical
luna output via cache, so their paired difference is exactly 0 and they are counted with d=0 over the whole set).
Generation = H.run_one logic (gate, gen_prompt, verify v3, abstain) with A's contexts; judge = H/judge.py prompt with sol,
in fixed batches of 6 (same batching for base and cand). LLM: A's llm.py copy (own cache), <= 3 codex threads.
Usage: run_llm.py <set> <tag> '<cand cfg json>' [--samples 2] [--ids id1,id2]    -> runs/<tag>_<set>.json"""
import os, sys, json, time, math, argparse
import numpy as np
from concurrent.futures import ThreadPoolExecutor
import a_core as A
H, GP, llm = A.H, A.GP, A.llm
sys.path.insert(0, r"C:\LegalRAG\scripts\eval")
import score as S  # noqa: E402
sys.path.insert(0, A.H_DIR)
import judge as HJ  # noqa: E402  (H/judge.py: only its PROMPT is used)
import rubric as RB  # noqa: E402  (H/rubric.py: price + wall model)

def build(W, qs, Q, cfg, nonce):
    A.set_cfg(cfg, nonce); out = {}
    for x in qs:  # single thread: CFG is global and t_det is timed without codex threads competing
        q = x["question"]; c = A.contexts(W, q, Q[q]); blocks = c["blocks"]
        reason = GP.gate(W, q, c["sel"], c["s1"])
        retrieved = list({json.dumps(r, sort_keys=True, ensure_ascii=False): r for r in
                          [GP.unit_ref(W, u) for u in c["units"][:10]] + [r for r, _ in blocks]}.values())
        out[x["id"]] = {"blocks": blocks, "reason": reason, "retrieved": retrieved, "prompt": None if reason else H.gen_prompt(q, blocks),
                        "t_det_ms": round(c["t_det"] * 1000, 1), "sel": [W.dk[k]["so_hieu"] for k in c["sel"]]}
    return out

def gen(W, x, b):
    rec = {"id": x["id"], "answer": "", "cited_refs": [], "retrieved_refs": b["retrieved"], "abstain": bool(b["reason"]),
           "abstain_reason": b["reason"], "calls": [], "t_det_ms": b["t_det_ms"], "sel": b["sel"]}
    if b["reason"]: return rec
    txt, sec, _ = llm.call(b["prompt"], effort="low")
    js = llm.parse_json(txt, True) or {"answer": txt, "claims": [], "insufficient": False}
    cites, bad = H.verify(js, b["blocks"], W)
    rec["calls"].append({"kind": "gen", "in_chars": len(b["prompt"]), "out_chars": len(txt), "luna_s": round(sec, 1)})
    rec.update({"answer": js.get("answer", ""), "cited_refs": cites, "bad_claims": bad, "insufficient": bool(js.get("insufficient"))})
    if js.get("insufficient") or not cites: rec.update({"abstain": True, "abstain_reason": "llm insufficient / no verified quote", "cited_refs": []})
    return rec

def judge(G, recs, ex):
    todo = [r for r in recs if G[r["id"]]["expected_context_refs"] and not r["abstain"] and r["answer"]]
    batches = [todo[j:j + 6] for j in range(0, len(todo), 6)]
    def one(b):
        items = "\n\n".join(f"### id={p['id']}\nCÂU HỎI: {G[p['id']]['question']}\nĐÁP ÁN CHUẨN: {G[p['id']]['ground_truth']}\n"
                            f"CÂU TRẢ LỜI HỆ THỐNG: {p['answer']}" for p in b)
        got = {}
        for attempt in range(2):
            txt, _, _ = llm.call(HJ.PROMPT + "\n" + items + ("\n" * attempt), model="gpt-6.1-sol")
            js = llm.parse_json(txt) or {}
            got = {str(s.get("id")): int(s.get("score", 0)) for s in js.get("scores", []) if str(s.get("score", "")).isdigit() or isinstance(s.get("score"), int)}
            if all(p["id"] in got for p in b): break
        return got
    J = {}
    for got in ex.map(one, batches): J.update({k: max(0, min(2, v)) for k, v in got.items()})
    return J

def perq(g, p, J):
    """protocol.per_question for one question (Perf contribution before averaging over answerable / unanswerable)."""
    if not g["expected_context_refs"]: return ("u", 10 * 0.15 * 0.5 * float(not p.get("cited_refs")))
    s = S.score_item(g["expected_context_refs"], p.get("cited_refs", []), p.get("retrieved_refs", []), (10,))
    return ("a", 10 * (0.25 * s["cite_doc_art_cov"] + 0.15 * s["cite_doc_art_cl_cov"] + 0.10 * s["recall@10_doc_art"]
                       + 0.35 * J.get(g["id"], 0) / 2 + 0.15 * 0.5 * (1 - bool(p.get("abstain")))))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("set"); ap.add_argument("tag"); ap.add_argument("cfg")
    ap.add_argument("--samples", type=int, default=2); ap.add_argument("--base", default="{}"); ap.add_argument("--ids", default="")
    a = ap.parse_args(); cfg, bcfg = json.loads(a.cfg), json.loads(a.base)
    W = A.world(); qs = H.load_set(a.set); G = {x["id"]: x for x in qs}; Q = A.qembed_bge([x["question"] for x in qs])
    res = {"set": a.set, "tag": a.tag, "cfg": cfg, "base_cfg": bcfg, "samples": a.samples, "per_sample": []}
    ex = ThreadPoolExecutor(3)  # brief: <= 3 codex threads per side
    for s in range(a.samples):
        B, C = build(W, qs, Q, bcfg, s), build(W, qs, Q, cfg, s)
        changed = [x for x in qs if (B[x["id"]]["prompt"], B[x["id"]]["reason"]) != (C[x["id"]]["prompt"], C[x["id"]]["reason"])]
        if a.ids: changed = [x for x in changed if x["id"] in a.ids.split(",")]
        t0 = time.time()
        rb = list(ex.map(lambda x: gen(W, x, B[x["id"]]), changed)); rc = list(ex.map(lambda x: gen(W, x, C[x["id"]]), changed))
        Jb, Jc = judge(G, rb, ex), judge(G, rc, ex)
        rows = []
        for x, pb, pc in zip(changed, rb, rc):
            kb, vb = perq(x, pb, Jb); _, vc = perq(x, pc, Jc)
            rows.append({"id": x["id"], "cat": x["category"], "kind": kb, "base": round(vb, 3), "cand": round(vc, 3), "Jb": Jb.get(x["id"]), "Jc": Jc.get(x["id"]),
                         "abs_b": pb["abstain"], "abs_c": pc["abstain"], "in_b": sum(c["in_chars"] for c in pb["calls"]), "in_c": sum(c["in_chars"] for c in pc["calls"]),
                         "out_b": sum(c["out_chars"] for c in pb["calls"]), "out_c": sum(c["out_chars"] for c in pc["calls"]),
                         "cites_b": pb["cited_refs"], "cites_c": pc["cited_refs"], "ans_b": pb["answer"], "ans_c": pc["answer"], "sel_b": pb["sel"], "sel_c": pc["sel"]})
        tok = {i: (len(B[i]["prompt"] or "") / 3, len(C[i]["prompt"] or "") / 3) for i in G}
        tdet = {i: (B[i]["t_det_ms"], C[i]["t_det_ms"]) for i in G}
        res["per_sample"].append({"n_changed": len(changed), "min": round((time.time() - t0) / 60, 1), "rows": rows,
                                  "in_tok_mean": [float(np.mean([v[0] for v in tok.values()])), float(np.mean([v[1] for v in tok.values()]))],
                                  "t_det_p50": [float(np.median([v[0] for v in tdet.values()])), float(np.median([v[1] for v in tdet.values()]))]})
        json.dump(res, open(os.path.join(A.A_DIR, "runs", f"{a.tag}_{a.set}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        print(f"sample {s}: changed {len(changed)}/{len(qs)} in {res['per_sample'][-1]['min']} min", flush=True)
    print(json.dumps(paired(qs, res), ensure_ascii=False))

def paired(qs, res):
    """d per question = mean over samples of (cand - base); questions with unchanged context in a sample count d=0.
    dPerf = mean d over answerable + mean d over unanswerable (rubric split); SE = paired SD/sqrt(n) (Miller 2411.00640)."""
    na = sum(bool(x["expected_context_refs"]) for x in qs); nu = len(qs) - na
    d = {x["id"]: [] for x in qs}
    for ps in res["per_sample"]:
        got = {r["id"]: r["cand"] - r["base"] for r in ps["rows"]}
        for i in d: d[i].append(got.get(i, 0.0))
    kind = {x["id"]: "a" if x["expected_context_refs"] else "u" for x in qs}
    out = {}
    for k, n in (("a", na), ("u", nu)):
        v = np.array([np.mean(d[i]) for i in d if kind[i] == k])
        out[k] = (float(v.mean()) if n else 0.0, float(v.std(ddof=1) / math.sqrt(n)) if n > 1 else 0.0, int((v != 0).sum()))
    dperf = out["a"][0] + out["u"][0]; se = math.sqrt(out["a"][1] ** 2 + out["u"][1] ** 2)
    return {"dPerf": round(dperf, 3), "se": round(se, 3), "n_changed_ans": out["a"][2], "n_changed_unans": out["u"][2],
            "verdict": "better" if dperf > 2 * se else "worse" if dperf < -2 * se else "tie"}

if __name__ == "__main__":
    main()
