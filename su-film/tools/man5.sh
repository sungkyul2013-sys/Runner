#!/bin/bash
# man5.sh threads take:a-b[:keep] ...   cloak+hood, coat and scarf for every take, in the background (work/man5)
S=/tmp/claude-0/s/673020358756/scratchpad; n=$1; shift; cd $S; X=/home/user/Runner/su-film/src; export NUMBA_NUM_THREADS=$n OMP_NUM_THREADS=$n
for t in "$@"; do k=${t%%:*}; a=${t##*:}; a=${a%%-*}; echo "$(date +%T) $t"; nice -n 19 venv/bin/python $X/perf1.py paths.json assets/mocap/bvh work/man5 $t 2>&1 | tail -1; nice -n 19 venv/bin/python $X/tunic.py paths.json work/man5 ${k}_$a 2>&1 | tail -1; nice -n 19 venv/bin/python $X/scarf.py paths.json work/man5 ${k}_$a 2>&1 | tail -1; done; echo ALLDONE
