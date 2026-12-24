#!/bin/bash
# dressrun.sh name   takes the solved embrace work/pair/<name>.npz through fingers, open arms, coarse cloth, fine wrinkles and layer order
S=/tmp/claude-0/s/673020358756/scratchpad; . $S/venv/bin/activate; cd /home/user/Runner/su-film/src; N=$1; P=$S/work/pair; U=$S/work/uni3; L=$S/logs/d_$N.txt; : > $L; run() { echo "== $(date +%T) $1" >> $L; shift; nice -n 3 "$@" >> $L 2>&1 || { echo "FAILED" >> $L; exit 1; }; }
[ -f $P/${N}_g.npz ] || run grip python grip.py $S/paths.json $P/$N.npz - $P/${N}_g.npz
[ -f $P/${N}_o.npz ] || run open python $S/scripts/opensearch.py $P/${N}_g.npz $P/${N}_o.npz
run coarse python uniform2.py $S/paths.json $P/${N}_o.npz $U/$N.npz .0115
run fine python uniform_fine.py $S/paths.json $P/${N}_o.npz $U/${N}_coarse.pkl $U/${N}_1.npz 1
run layers python layers.py $S/paths.json $U/${N}_1.npz $U/${N}_2.npz
echo "== $(date +%T) DRESSED" >> $L
