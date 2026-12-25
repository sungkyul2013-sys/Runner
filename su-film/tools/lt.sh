#!/bin/bash
# lt.sh name '{json}' '{finish json}'
S=/tmp/claude-0/s/673020358756/scratchpad; . $S/venv/bin/activate; F=/home/user/Runner/su-film/src/finish.py
python $S/scripts/land_try.py -- "$(python3 -c "import json,sys; d=json.loads(sys.argv[1]); d['paper']='$S/assets/paper/world'; d['out']='$S/work/exr/$1.exr'; print(json.dumps(d))" "$2")" 2>&1 | grep -E "land|ground|felt|built|render |Error|line [0-9]" ; python $F $S/work/exr/$1.exr $S/renders/p1/$1.jpg "${3:-{\}}" 2>&1 | tail -3
