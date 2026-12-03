# D6/final reproduction check on dev data, caches only (0 codex, 0 Jev USD). Expected (holdout5): base 8.152 -> K1 8.732,
# dPerf +0.581 +- 0.186; S-J60 vs K1: dPerf 0, 46/46 Jev answers = experiments/D6/A outputs, A's a_model.simulate == hard_cand.
export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1; PY=/c/LegalRAG/experiments/C/.venv/Scripts/python.exe
cd /c/LegalRAG/experiments/D6/final
$PY freeze.py --check || exit 1
for c in base K1; do $PY run_final.py holdout5 $c --cache-only || exit 1; done
$PY run_final.py holdout5 S-J60 --cache-only --jev-cache-only --jev-cache C:/LegalRAG/experiments/D6/final/jev_cache_seedA.json || exit 1
cp ../B/k1/runs_d5ref/{base,K1}_s?_holdout5.judge_sol.json runs/
$PY score_final.py holdout5 base K1 && $PY score_final.py holdout5 K1 S-J60
