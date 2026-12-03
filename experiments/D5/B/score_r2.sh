export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1; PY=/c/LegalRAG/experiments/C/.venv/Scripts/python.exe
cd /c/LegalRAG/experiments/D5/B
$PY score2.py dev5 B0 RX PX PRX P2X P2RX
$PY score2.py h34 B0 A2 A2P A2PR A2P2 A2P2R
$PY score2.py h34 A2P A2PR
$PY score2.py h34 A2P2 A2P2R
echo SCORE_ALL_DONE
