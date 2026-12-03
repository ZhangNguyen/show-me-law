set -e
export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1; PY=/c/LegalRAG/experiments/C/.venv/Scripts/python.exe
cd /c/LegalRAG/experiments/H/runs/complex
$PY diag.py holdout4 diag_holdout4.json
$PY adaptive.py holdout4 h4base_s0 --base
$PY adaptive.py holdout4 h4base_s1 --base --s1
$PY adaptive.py holdout4 h4AD_s0
$PY adaptive.py holdout4 h4AD_s1 --s1
