#!/bin/bash
# Round 3: holdout2, 3 frozen configs x 2 samples (NONCE 0/1), judge sol. Configs = runs/FROZEN_round3.json.
cd /c/LegalRAG/experiments/H
export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1
PY=/c/LegalRAG/experiments/C/.venv/Scripts/python.exe
$PY freeze.py --round3 --check || exit 1
BASE='"EMB":"06b","S1_HARD":0.40,"S1_LOW":0.57,"VERIFY":"v3","PARSE":"v2","QUOTE":"v2","UNITS":"dense"'
FIN="$BASE"',"HEADER_CAP":800,"SPECIAL_CAP":1500,"SL_NB":0,"SLICE_CAP":1500,"TOPN":1,"PICK_SL":2,"PROMPT":"v2"'
for n in 0 1; do
  $PY h_core.py --method M2 --set holdout2 --tag e06base_s$n --cfg "{$BASE,\"NONCE\":$n}" | cut -c1-120
  $PY h_core.py --method M2 --set holdout2 --tag e06final_s$n --cfg "{$FIN,\"NONCE\":$n}" | cut -c1-120
  $PY h_core.py --method M2 --set holdout2 --tag e06finalc1_s$n --cfg "{$FIN,\"CHECKLIST\":true,\"NONCE\":$n}" | cut -c1-120
done
$PY judge.py runs/e06base_s0_M2_holdout2.jsonl runs/e06base_s1_M2_holdout2.jsonl runs/e06final_s0_M2_holdout2.jsonl runs/e06final_s1_M2_holdout2.jsonl runs/e06finalc1_s0_M2_holdout2.jsonl runs/e06finalc1_s1_M2_holdout2.jsonl
echo ROUND3_RUNS_DONE
