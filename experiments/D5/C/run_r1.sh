set -e
export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1; PY=/c/LegalRAG/experiments/C/.venv/Scripts/python.exe
cd /c/LegalRAG/experiments/D5/C
$PY gen.py dev4 base_s0
$PY gen.py holdout3 base_s0
$PY gen.py holdout4 v4_s0 --prompt v4
$PY gen.py holdout3 v4_s0 --prompt v4
$PY gen.py dev4 v4_s0 --prompt v4
for f in runs/base_s0_dev4.jsonl runs/base_s0_holdout3.jsonl runs/v4_s0_holdout4.jsonl runs/v4_s0_holdout3.jsonl runs/v4_s0_dev4.jsonl; do
  $PY -c "import json,sys; R=[json.loads(l) for l in open('$f',encoding='utf-8')]; e=[r['id'] for r in R if 'error' in r]; assert not e, e"
  $PY judge.py $f
done
echo DONE
