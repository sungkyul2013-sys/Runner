#!/bin/bash
# p1.sh name '{json}' '{finish}'
S=/tmp/claude-0/s/673020358756/scratchpad; . $S/venv/bin/activate; X=/home/user/Runner/su-film/src
python $X/p1.py -- "$(python3 -c "import json,sys; d=json.loads(sys.argv[1].replace('@M','$S/work/man')); d['paper']='$S/assets/paper/world'; d['paths']='$S/paths.json'; d['out']='$S/work/exr/$1.exr'; print(json.dumps(d))" "$2")" > $S/logs/$1.log 2>&1; grep -E "^\[set|^built|^frame|Error|line [0-9]|error" $S/logs/$1.log; python $X/finish.py $S/work/exr/$1.exr $S/renders/p1/$1.jpg "${3:-{\}}" 2>&1 | tail -3
