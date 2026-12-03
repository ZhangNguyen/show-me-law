#!/bin/bash
# Resume round 3 after the codex usage limit (reset 00:57): redo final_s1 (4 quota errors; other 36 from cache), finalc1_s1, judge.
cd /c/LegalRAG/experiments/H
export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1
PY=/c/LegalRAG/experiments/C/.venv/Scripts/python.exe
$PY freeze.py --round3 --check || exit 1
BASE='"EMB":"06b","S1_HARD":0.40,"S1_LOW":0.57,"VERIFY":"v3","PARSE":"v2","QUOTE":"v2","UNITS":"dense"'
FIN="$BASE"',"HEADER_CAP":800,"SPECIAL_CAP":1500,"SL_NB":0,"SLICE_CAP":1500,"TOPN":1,"PICK_SL":2,"PROMPT":"v2"'
$PY h_core.py --method M2 --set holdout2 --tag e06final_s1 --cfg "{$FIN,\"NONCE\":1}" | cut -c1-120
$PY h_core.py --method M2 --set holdout2 --tag e06finalc1_s1 --cfg "{$FIN,\"CHECKLIST\":true,\"NONCE\":1}" | cut -c1-120
$PY judge.py runs/e06base_s0_M2_holdout2.jsonl runs/e06base_s1_M2_holdout2.jsonl runs/e06final_s0_M2_holdout2.jsonl runs/e06final_s1_M2_holdout2.jsonl runs/e06finalc1_s0_M2_holdout2.jsonl runs/e06finalc1_s1_M2_holdout2.jsonl
grep -l '"error"' runs/e06*_s?_M2_holdout2.jsonl && echo ERRORS_LEFT
echo ROUND3_RUNS_DONE
