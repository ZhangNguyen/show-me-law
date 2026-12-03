# Reproduce round-2 numbers on dev5 from cache only (0 codex calls): base and K1, 2 samples, then pooled paired score.
# Expected: base Perf 8.885, K1 9.170, dPerf +0.285 +- 0.085, pass_all_hard true (B round 2, runs/score_r2_log.txt).
export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1; PY=/c/LegalRAG/experiments/C/.venv/Scripts/python.exe
cd /c/LegalRAG/experiments/D5/final
$PY freeze.py --check || exit 1
for c in base K1; do for s in holdout4 holdout3 dev4; do $PY run_final.py $s $c --cache-only || exit 1; done; done
$PY score_final.py dev5 base K1 --pool dev4,holdout3,holdout4
