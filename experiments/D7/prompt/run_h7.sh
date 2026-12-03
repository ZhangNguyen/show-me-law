# Coordinator: single blind run of holdout7 per docs/research/debate6/PREREG_holdout7.md (K1 -> S-J60 -> K1P, one process)
export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1; PY=/c/LegalRAG/experiments/C/.venv/Scripts/python.exe
cd /c/LegalRAG/experiments/D7/prompt
echo "start $(date)"
for c in K1 S-J60 K1P; do for i in 1 2 3; do $PY run_final.py holdout7 $c --final && break; echo "retry $c $i $(date)"; sleep 300; done; done
$PY score_final.py holdout7 K1 S-J60 K1P --final
$PY score_final.py holdout7 S-J60 K1P --final
echo "H7_DONE $(date)"
