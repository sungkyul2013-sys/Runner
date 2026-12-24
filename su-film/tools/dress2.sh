#!/bin/bash
# dress2.sh name   trousers again, then fine wrinkles, layer order, pressing
S=/tmp/claude-0/s/673020358756/scratchpad; . $S/venv/bin/activate; cd /home/user/Runner/su-film/src; N=$1; P=$S/work/pair; U=$S/work/uni3; L=$S/logs/d2_$N.txt; : > $L; run() { echo "== $(date +%T) $1" >> $L; shift; nice -n -8 "$@" >> $L 2>&1 || { echo "FAILED" >> $L; exit 1; }; }
run trousers python $S/scripts/retrouser.py $S/paths.json $P/${N}_o.npz $N
run fine python uniform_fine.py $S/paths.json $P/${N}_o.npz $U/${N}_coarse.pkl $U/${N}_1.npz 1
run layers python layers.py $S/paths.json $U/${N}_1.npz $U/${N}_2.npz
run press python $S/scripts/press.py $U/${N}_2.npz $U/${N}_3.npz
echo "== $(date +%T) DRESSED" >> $L
