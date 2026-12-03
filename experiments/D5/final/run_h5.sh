export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1; PY=/c/LegalRAG/experiments/C/.venv/Scripts/python.exe
cd /c/LegalRAG/experiments/D5/final
echo "start $(date)"
$PY freeze.py --check || exit 1
for c in base K1; do for i in 1 2 3; do $PY run_final.py holdout5 $c --final && break; echo "retry $c $i $(date)"; sleep 300; done; done
$PY score_final.py holdout5 base K1 --final
echo "H5_DONE $(date)"
