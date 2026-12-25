#!/bin/bash
# perf.sh threads take...   (runs in the background, one log per batch)
S=/tmp/claude-0/s/673020358756/scratchpad; n=$1; shift; cd $S; NUMBA_NUM_THREADS=$n nohup nice -n 5 venv/bin/python /home/user/Runner/su-film/src/perf1.py paths.json assets/mocap/bvh ${OUT:-work/man} "$@" > logs/perf_$(echo $1 | tr ':' '_').txt 2>&1 &
