# round 2 runs (B). Order = cheapest/cached first. 3 codex threads, one process at a time.
export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1; PY=/c/LegalRAG/experiments/C/.venv/Scripts/python.exe
cd /c/LegalRAG/experiments/D5/B
for s in 0 1; do S1=""; [ $s = 1 ] && S1="--s1"
  for sub in holdout4 dev4 holdout3; do
    $PY r2.py $sub B0_s$s --ret base --policy strict $S1
    $PY r2.py $sub RX_s$s --ret base --policy strict --rescue --p2 old $S1
    $PY r2.py $sub PX_s$s --ret base --policy P $S1
    $PY r2.py $sub PRX_s$s --ret base --policy P --rescue --p2 old $S1
  done
done
for s in 0 1; do S1=""; [ $s = 1 ] && S1="--s1"
  for sub in holdout4 holdout3; do
    $PY r2.py $sub A2_s$s --ret A2 --policy strict $S1
    $PY r2.py $sub A2P_s$s --ret A2 --policy P $S1
    $PY r2.py $sub A2PR_s$s --ret A2 --policy P --rescue --p2 old $S1
  done
done
echo ALL_DONE
