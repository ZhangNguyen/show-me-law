# D7: K1 with gpt-6.1-terra medium generation on holdout5 + holdout6 (already-scored sets; model swap only, no tuning)
export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1; PY=/c/LegalRAG/experiments/C/.venv/Scripts/python.exe
cd /c/LegalRAG/experiments/D7/terra
echo "start $(date)"
for s in holdout5 holdout6; do for i in 1 2 3; do $PY run_final.py $s K1T --final && break; echo "retry $s $i $(date)"; sleep 300; done; done
$PY score_final.py holdout5 K1 K1T
$PY score_final.py holdout6 K1 K1T --final
echo "TERRA_DONE $(date)"
