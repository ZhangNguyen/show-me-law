export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1; PY=/c/LegalRAG/experiments/C/.venv/Scripts/python.exe
cd /c/LegalRAG/experiments/D5/B
for s in 0 1; do S1=""; [ $s = 1 ] && S1="--s1"
  for sub in holdout4 holdout3 dev4; do
    $PY r2.py $sub P2X_s$s --ret base --policy P2 $S1
    $PY r2.py $sub P2RX_s$s --ret base --policy P2 --rescue --p2 old $S1
  done
  for sub in holdout4 holdout3; do
    $PY r2.py $sub A2P2_s$s --ret A2 --policy P2 $S1
    $PY r2.py $sub A2P2R_s$s --ret A2 --policy P2 --rescue --p2 old $S1
  done
done
echo ALL_DONE
