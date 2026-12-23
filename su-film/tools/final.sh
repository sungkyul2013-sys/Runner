#!/bin/bash
# final.sh width spp name...   renders the finished scenes one after another (THREADS=n)
S=/tmp/claude-0/s/673020358756/scratchpad; w=$1; q=$2; shift 2
for n in "$@"; do mapfile -t J < <(python3 -I $S/scripts/shots.py $n $w $q ${THREADS:-3}); [ $w -gt 1000 ] && T=F$n || T=T$n; echo "$(date +%T) $n start"; nice -n 6 bash $S/scripts/s2.sh $T "${J[0]}" "${J[1]}"; echo "$(date +%T) $n done"; done; echo QUEUEDONE
