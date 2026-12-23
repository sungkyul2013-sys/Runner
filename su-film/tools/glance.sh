#!/bin/bash
# glance.sh width spp threads names...   small tests of several scenes -> renders/s2/g<name>.jpg
S=/tmp/claude-0/s/673020358756/scratchpad; w=$1; q=$2; t=$3; shift 3; for n in "$@"; do timeout 170 bash $S/scripts/try.sh g$n $w $q $t $n '{}' > $S/logs/g$n.txt 2>&1; echo "$(date +%T) $n $(tail -1 $S/logs/g$n.txt | cut -c1-120)"; done
