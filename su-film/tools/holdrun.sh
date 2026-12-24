#!/bin/bash
# holdrun.sh name recording frame '{HOLD json}' [rounds]   one embrace from a recording: solve, then draw it
S=/tmp/claude-0/s/673020358756/scratchpad; . $S/venv/bin/activate; cd /home/user/Runner/su-film/src; export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
HOLD="$4" SOLVE=$5 nice -n 4 python hold.py $S/paths.json $S/assets/mocap/interhuman/motions_$2.pkl $3 $S/work/pair/$1.npz > $S/logs/h_$1.txt 2>&1
python $S/scripts/pairview.py $S/renders/check/$1.jpg $S/work/pair/$1.npz ${VIEWS:-0,6 45,6 90,6 135,6 180,6 225,6 270,6 315,6} >> $S/logs/h_$1.txt 2>&1; echo FINISHED >> $S/logs/h_$1.txt
