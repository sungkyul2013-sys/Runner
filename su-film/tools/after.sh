#!/bin/bash
# after.sh <pid> <log> width spp names...   start the next queue when the running one has finished
S=/tmp/claude-0/s/673020358756/scratchpad; p=$1; l=$2; shift 2; while kill -0 $p 2>/dev/null; do sleep 2; done; THREADS=${THREADS:-3} bash $S/scripts/final.sh "$@" > $l 2>&1
