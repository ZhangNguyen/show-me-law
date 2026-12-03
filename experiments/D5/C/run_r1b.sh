set -e
export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1; PY=/c/LegalRAG/experiments/C/.venv/Scripts/python.exe
cd /c/LegalRAG/experiments/D5/C
chk() { $PY -c "import json; R=[json.loads(l) for l in open('$1',encoding='utf-8')]; e=[r['id'] for r in R if 'error' in r]; assert not e, e"; }
for f in runs/base_s0_dev4.jsonl runs/base_s0_holdout3.jsonl runs/P_s0_dev4.jsonl runs/P_s0_holdout3.jsonl runs/P_s0_holdout4.jsonl runs/P_s1_holdout4.jsonl; do chk $f; $PY judge.py $f; done
$PY gen.py holdout4 v4_s0 --prompt v4; chk runs/v4_s0_holdout4.jsonl; $PY judge.py runs/v4_s0_holdout4.jsonl
$PY gen.py holdout3 v4_s0 --prompt v4; chk runs/v4_s0_holdout3.jsonl; $PY judge.py runs/v4_s0_holdout3.jsonl
$PY gen.py dev4 v4_s0 --prompt v4; chk runs/v4_s0_dev4.jsonl; $PY judge.py runs/v4_s0_dev4.jsonl
echo DONE
