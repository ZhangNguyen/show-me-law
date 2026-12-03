"""0 LLM: how often does the LLM-insufficient path throw away a non-empty answer? answerable vs unanswerable, existing runs."""
import json, glob, os
EV = r"C:\LegalRAG\data\eval"
gold = {}
for f in glob.glob(EV + r"\*.jsonl"):
    if any(k in f for k in ("benchmark_v2", "benchmark_complex", "holdout_blind", "holdout2_blind", "holdout3_blind", "holdout4_blind")):
        for l in open(f, encoding="utf-8"):
            if l.strip(): x = json.loads(l); gold[x["id"]] = x
files = [r"C:\LegalRAG\experiments\H\runs\d4r2\M2-A-final_M2_dev4.jsonl"] + glob.glob(r"C:\LegalRAG\experiments\H\runs\e06final_s*_M2_holdout3.jsonl") \
      + glob.glob(r"C:\LegalRAG\experiments\H\runs\complex\h4base_s*_holdout4.jsonl")
for f in files:
    R = [json.loads(l) for l in open(f, encoding="utf-8") if l.strip()]
    c = {"ans_llm_abst": 0, "ans_llm_abst_with_text": 0, "ans_gate_abst": 0, "un_llm_abst": 0, "un_gate_abst": 0, "un_answered": 0, "n_ans": 0, "n_un": 0}
    ex = []
    for r in R:
        a = bool(gold[r["id"]]["expected_context_refs"]); c["n_ans" if a else "n_un"] += 1
        llm_ab = r["abstain"] and "llm" in (r.get("abstain_reason") or "")
        gate_ab = r["abstain"] and not llm_ab
        if a:
            c["ans_llm_abst"] += llm_ab; c["ans_gate_abst"] += gate_ab
            if llm_ab and len((r.get("answer") or "").split()) > 0: c["ans_llm_abst_with_text"] += 1; ex.append(r["id"])
        else:
            c["un_llm_abst"] += llm_ab; c["un_gate_abst"] += gate_ab; c["un_answered"] += not r["abstain"]
    print(os.path.basename(f), c, ex)
