set -e
export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1; PY=/c/LegalRAG/experiments/C/.venv/Scripts/python.exe
cd /c/LegalRAG/experiments/D5/C
chk() { $PY -c "import json; R=[json.loads(l) for l in open('$1',encoding='utf-8')]; e=[r['id'] for r in R if 'error' in r]; assert not e, e"; }
$PY gen.py holdout4 v5_s0 --prompt v5; chk runs/v5_s0_holdout4.jsonl; $PY judge.py runs/v5_s0_holdout4.jsonl
$PY gen.py holdout4 v5P_s0 --prompt v5 --policy partial --workers 1; $PY judge.py runs/v5P_s0_holdout4.jsonl
$PY gen.py holdout3 v5_s0 --prompt v5; chk runs/v5_s0_holdout3.jsonl; $PY judge.py runs/v5_s0_holdout3.jsonl
$PY gen.py holdout3 v5P_s0 --prompt v5 --policy partial --workers 1; $PY judge.py runs/v5P_s0_holdout3.jsonl
echo DONE
