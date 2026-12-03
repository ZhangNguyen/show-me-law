# Coordinator: single blind run of holdout6 per PREREG_holdout6.md §4 (one process at a time, base -> K1 -> S-J60).
export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1; PY=/c/LegalRAG/experiments/C/.venv/Scripts/python.exe
cd /c/LegalRAG/experiments/D6/final
echo "start $(date)"
$PY freeze.py --check || exit 1
for c in base K1 S-J60; do for i in 1 2 3; do $PY run_final.py holdout6 $c --final && break; echo "retry $c $i $(date)"; sleep 300; done; done
$PY score_final.py holdout6 base K1 S-J60 --final
$PY score_final.py holdout6 K1 S-J60 --final
echo "H6_DONE $(date)"
