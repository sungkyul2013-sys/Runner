#!/bin/bash
# men.sh npz out size spp center dist lens views...   (THREADS, SKY, SUN, FINE from the environment)
S=/tmp/claude-0/s/673020358756/scratchpad; . $S/venv/bin/activate; cd /home/user/Runner/su-film/src
export HDR=$S/assets/polyhaven/hdri SKY=${SKY:-kloofendal_overcast_puresky_1k}
python soldiers2.py -- "$1" $S/renders/check/$2.jpg "${@:3}" > $S/logs/men_$2.log 2>&1; grep -E "Error|error|File \"/home|line [0-9]+" $S/logs/men_$2.log | tail -6
