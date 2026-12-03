# D5/A round 3: base, K1 (=P2R, B's config), A3, K2 (=A3+P2+R) on dev4/holdout3/holdout4 x 2 samples, via B's r2.py (copied)
set -e
export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1; PY=/c/LegalRAG/experiments/C/.venv/Scripts/python.exe
cd /c/LegalRAG/experiments/D5/A/k2
for spec in "base:--ret base --policy strict" "P2R:--ret base --policy P2 --rescue" "A3:--ret A3 --policy strict" "K2:--ret A3 --policy P2 --rescue"; do
  tag=${spec%%:*}; args=${spec#*:}
  for sub in holdout4 holdout3 dev4; do
    for n in 0 1; do
      f=runs/${tag}_s${n}_${sub}.jsonl; [ -s "$f" ] && continue
      s1=""; [ $n = 1 ] && s1="--s1"
      echo "== $tag s$n $sub $(date +%H:%M)"; $PY r2.py $sub ${tag}_s$n $args $s1
    done
  done
done
echo ALL-DONE
