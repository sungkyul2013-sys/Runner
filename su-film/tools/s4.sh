#!/bin/bash
# s3.sh name '{shot json}' '{finish json}'  -> renders/s3/name.jpg
S=/tmp/claude-0/s/673020358756/scratchpad; . $S/venv/bin/activate; X=/home/user/Runner/su-film/src; mkdir -p $S/renders/s3 $S/work/exr; rm -f $S/work/exr/s3_$1_*.exr
python $X/${PROG:-scene3.py} -- "$(python3 -c "import json,sys; d=json.loads(sys.argv[1]); d['out']='$S/work/exr/s3_$1_%04d.exr'; print(json.dumps(d))" "$2")" > $S/logs/s3_$1.log 2>&1; grep -E "^built|^frame|Error|line [0-9]|error|Killed" $S/logs/s3_$1.log | cut -c1-300
python - "$1" "${3:-{\}}" <<'PY'
import sys, json, glob; sys.path.insert(0,'/home/user/Runner/su-film/src'); import finish as F
S='/tmp/claude-0/s/673020358756/scratchpad/'; n,k=sys.argv[1],json.loads(sys.argv[2]); L=sorted(glob.glob(f'{S}work/exr/s3_{n}_*.exr'))
for f in L: F.save(F.finish(F.load(f),**k),f'{S}renders/s3/{n}' + ('' if len(L)==1 else '_'+f[-8:-4]) + '.jpg')
PY
