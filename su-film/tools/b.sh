#!/bin/bash
# b.sh out width spp threads scene '{overrides}'   one picture of set B -> renders/b/<out>.jpg
S=/tmp/claude-0/s/673020358756/scratchpad; . $S/venv/bin/activate; X=/home/user/Runner/su-film/src; mkdir -p $S/renders/b $S/work/exr; mapfile -t J < <(python -I $S/scripts/shotsb.py "$5" "$2" "$3" "$4" "${6:-{\}}"); rm -f $S/work/exr/b_$1_*.exr
[[ "${J[1]}" == *'"stand"'* || "${J[1]}" == *uni3/E1* ]] && export TWIST=1 BUILD=soldier
python $X/${J[0]}.py -- "$(python -c "import json,sys; d=json.loads(sys.argv[1]); d['out']='$S/work/exr/b_$1_%04d.exr'; print(json.dumps(d))" "${J[1]}")" > $S/logs/b_$1.log 2>&1; grep -E "^\[set|^built|^frame|Error|line [0-9]|error|Killed" $S/logs/b_$1.log | cut -c1-300 | tail -8
python - "$1" "${J[2]}" <<'PY'
import sys, json, glob; sys.path.insert(0,'/home/user/Runner/su-film/src'); import finish as F
S='/tmp/claude-0/s/673020358756/scratchpad/'; n,k=sys.argv[1],json.loads(sys.argv[2]); L=sorted(glob.glob(f'{S}work/exr/b_{n}_*.exr'))
for f in L: F.save(F.finish(F.load(f),**k),f'{S}renders/b/{n}' + ('' if len(L)==1 else '_'+f[-8:-4]) + '.jpg')
PY
