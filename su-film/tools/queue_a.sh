#!/bin/bash
# first quick looks at the scenes that changed, then the approved ones at full size
S=/tmp/claude-0/s/673020358756/scratchpad
bash $S/scripts/glance.sh 860 24 4 09 14 08 01 11
THREADS=4 bash $S/scripts/final.sh 1920 80 06 12 05 04 02 15 13 07 10
