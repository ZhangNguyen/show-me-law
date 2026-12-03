# D7/prompt: dev check on holdout5 (already scored): K1P (luna low + v6), K1PS (gpt-6.2-sol low + v6) vs K1
export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1; PY=/c/LegalRAG/experiments/C/.venv/Scripts/python.exe
cd /c/LegalRAG/experiments/D7/prompt
echo "start $(date)"
for c in K1P K1PS; do for i in 1 2 3; do $PY run_final.py holdout5 $c && break; echo "retry $c $i $(date)"; sleep 300; done; done
$PY score_final.py holdout5 K1 K1P K1PS
echo "DONE $(date)"
