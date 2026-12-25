#!/bin/bash
# hv.sh out size spp '{cloth}' view...   the teacher's head alone, lit like the close-up
S=/tmp/claude-0/s/673020358756/scratchpad; cd $S; . venv/bin/activate; O=$1; Z=$2; N=$3; C=$4; shift 4
SUN=246,10.5,9 SKYE=${SKYE:-.9} WHO=north CLOTH="$C" THREADS=${THREADS:-3} HEADSUB=2 LIM=12000000 scripts/light.sh nice -n -10 timeout 280 python scripts/hairview.py -- work/uni3/E1_12.npz renders/check/$O.jpg $Z $N "$@" 2>&1 | grep -E "Error|error|line [0-9]|hair|DONE|brow" | cut -c1-300
