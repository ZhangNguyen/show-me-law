"""C round 1, 0 LLM: answerable questions whose context is sufficient (diag) but J<2 (sol), holdout4 base s0/s1."""
import json, sys
R = r"C:\LegalRAG\experiments\H\runs\complex"
gold = {x["id"]: x for x in map(json.loads, open(r"C:\LegalRAG\data\eval\holdout4_blind.jsonl", encoding="utf-8"))}
diag = {r["id"]: r for r in json.load(open(R + r"\diag_holdout4.json", encoding="utf-8"))}
run = [{r["id"]: r for r in map(json.loads, open(R + rf"\h4base_s{n}_holdout4.jsonl", encoding="utf-8"))} for n in (0, 1)]
J = [json.load(open(R + rf"\h4base_s{n}_holdout4.judge_sol.json")) for n in (0, 1)]
for i, g in gold.items():
    if not g["expected_context_refs"]: continue
    js = [J[n].get(i, 0) for n in (0, 1)]
    if min(js) == 2: continue
    print(f"=== {i} {g['category']} suff={diag[i]['base']['suff']} J={js} abst={[run[n][i]['abstain'] for n in (0,1)]}")
    print("Q:", g["question"]); print("GT:", g["ground_truth"])
    for n in (0, 1): print(f"A{n} ({len(run[n][i]['answer'].split())}w):", run[n][i]["answer"] or run[n][i].get("abstain_reason"))
