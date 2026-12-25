#!/bin/bash
S=/tmp/claude-0/s/673020358756/scratchpad; cd /home/user/Runner/su-film/src; . $S/venv/bin/activate; export OMP_NUM_THREADS=2
python blood.py impact $S/work/blood/I1 $S/work/blood/F1/006.npz 2.6 9 > $S/logs/I1.txt 2>&1
python blood.py crown $S/work/blood/C1 $S/work/blood/F1/006.npz 3.0 7 > $S/logs/C1.txt 2>&1
