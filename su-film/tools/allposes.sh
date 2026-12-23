#!/bin/bash
# allposes.sh threads take...  one after another, in the background
S=/tmp/claude-0/s/673020358756/scratchpad; n=$1; shift; cd $S
for t in "$@"; do echo "$(date +%T) $t"; NUMBA_NUM_THREADS=$n nice -n 6 venv/bin/python /home/user/Runner/su-film/src/perf1.py paths.json assets/mocap/bvh work/man3 $t 2>&1 | tail -1; done; echo ALLDONE
