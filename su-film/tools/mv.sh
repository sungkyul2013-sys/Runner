#!/bin/bash
# mv.sh name npz '{json}' '{finish}'
S=/tmp/claude-0/s/673020358756/scratchpad; . $S/venv/bin/activate
python $S/scripts/man_view.py -- "$(python3 -c "import json,sys; d=json.loads(sys.argv[1]); d['npz']='$S/work/man/$2.npz'; d['out']='$S/work/exr/$1.exr'; print(json.dumps(d))" "${3:-{\}}")" 2>&1 | grep -E "^render|Error|line [0-9]"; python /home/user/Runner/su-film/src/finish.py $S/work/exr/$1.exr $S/renders/p1/$1.jpg "${4:-{\}}" 2>&1 | tail -3
